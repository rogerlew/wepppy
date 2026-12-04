"""One-slot worker-pool probe. Only the receiver wait label and monitor clock are synthetic."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from types import SimpleNamespace
from uuid import uuid4

import redis
import rq
from rq import Queue, Retry, Worker
from rq.registry import FailedJobRegistry, StartedJobRegistry
from rq.worker_pool import WorkerPool

from tests.rq.cancel_directory_lock_probe import cleanup_probe_children


EVIDENCE_DIR = Path("roads/vector_upload_attempts/probe")
EVIDENCE_CONTENT = b"retained input for incident qualification"


def allow_disposable_redis_only(event, args):
    if event == "socket.connect" and isinstance(args[1], tuple):
        raise AssertionError("Disposable fork probe attempted a TCP connection")


def inject_receiver_wait():
    from wepppy.rq import fork_stall, project_rq

    # Keep the healthy copy quick while giving both faulted jobs a live receiver.
    real_build = project_rq._build_fork_rsync_cmd

    def throttled(destination, **kwargs):
        cmd = real_build(destination, **kwargs)
        if Path(destination).name.startswith("stall-"):
            cmd.insert(1, "--bwlimit=32")
        return cmd

    project_rq._build_fork_rsync_cmd = throttled
    real_sample = fork_stall._sample_family
    stopped = set()

    def wait_sample(horse_pid, root_pid, writer_fd, identity):
        sample = real_sample(horse_pid, root_pid, writer_fd, identity)
        if sample is None:
            return None
        try:
            command = Path(f"/proc/{root_pid}/cmdline").read_bytes()
        except FileNotFoundError:
            return None
        destination = os.fsdecode(command.rstrip(b"\0").split(b"\0")[-1])
        if not Path(destination).name.startswith("stall-"):
            return sample
        if sample.receiver_pid not in stopped:
            try:
                fd = os.pidfd_open(sample.receiver_pid)
                try:
                    signal.pidfd_send_signal(fd, signal.SIGSTOP)
                finally:
                    os.close(fd)
            except ProcessLookupError:
                return None
            stopped.add(sample.receiver_pid)
            print("Frozen rsync receiver", sample.receiver_pid, "injected wait_on_commit, real process counters", flush=True)
        return replace(sample, wait="wait_on_commit")

    fork_stall._sample_family = wait_sample
    fork_stall.time = SimpleNamespace(monotonic=lambda: time.monotonic() * 25)


def enqueue_fork(queue, name):
    from wepppy.nodb.core import Ron
    from wepppy.rq import project_rq
    from wepppy.weppcloud.utils import helpers

    connection = queue.connection
    source_id = f"source-{uuid4().hex}"
    source = Path(helpers.get_primary_wd(source_id))
    source.mkdir(parents=True)
    Ron(str(source), "canada-wbt-mofe.cfg", initialize_components=False)
    (source / "000-output.bin").write_bytes(os.urandom(1024 * 1024))
    evidence = source / EVIDENCE_DIR
    evidence.mkdir(parents=True)
    (evidence / "payload.upload").write_bytes(EVIDENCE_CONTENT)
    (evidence / "normalization.json").write_text(json.dumps(dict(
        schema="vector-normalization-v1", status="rejected", actor={"kind": "human", "user_id": 42},
        project_identity=f"run:{source_id}", attempt_id="probe", source_size=len(EVIDENCE_CONTENT),
        source_sha256=hashlib.sha256(EVIDENCE_CONTENT).hexdigest(),
    )))
    dest_id = f"{name}-{uuid4().hex}"
    job_id = str(uuid4())
    planned = f"rq:fork:planned:{dest_id}"
    connection.hset(planned, mapping=dict(job_id=job_id, source_runid=source_id,
                                          target_runid=dest_id, state="enqueued"))
    retry = Retry(max=2) if name.startswith("stall-") else None
    return queue.enqueue(project_rq.fork_rq, source_id, dest_id, job_id=job_id, job_timeout=40, retry=retry)


def run(root):
    sys.addaudithook(allow_disposable_redis_only)
    mount = subprocess.check_output(["findmnt", "-n", "-T", str(root), "-o", "FSTYPE"], text=True).strip()
    rsync = subprocess.check_output(["rsync", "--version"], text=True).splitlines()[0]
    print(f"Qualification filesystem={mount} uid={os.getuid()} gid={os.getgid()} "
          f"kernel={os.uname().release} rq={rq.__version__} {rsync}", flush=True)
    runs = root / "runs"
    runs.mkdir()
    coord = root / "coordination"
    coord.mkdir()
    os.environ.update(
        QUERY_CATALOG_ROOTS_JSON=json.dumps([dict(path=str(runs), namespace="probe",
                                                  coordination=str(coord), layout="sharded")]),
        VECTOR_UPLOAD_RUN_FILESYSTEM_ID=root.name, VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT=str(runs),
    )
    from wepppy.config import redis_settings
    # The production NoDb socket pool also configures TCP keepalive. This
    # disposable server accepts Unix socket clients exclusively.
    original_kwargs = redis_settings.redis_connection_kwargs

    def unix_kwargs(*args, **kwargs):
        options = original_kwargs(*args, **kwargs)
        for key in ("socket_keepalive", "socket_keepalive_options", "socket_connect_timeout"):
            options.pop(key, None)
        return options

    redis_settings.redis_connection_kwargs = unix_kwargs
    from wepppy.microservices import vector_upload_normalization as retention
    from wepppy.nodb.core import Ron
    from wepppy.rq.directory_locks import prepare_containment
    from wepppy.rq.rq_worker import WepppyRqWorker
    from wepppy.weppcloud.utils import helpers

    helpers.PRIMARY_RUNS_ROOT = str(runs)
    helpers.LEGACY_RUNS_ROOT = str(root / "legacy")
    lock = redis.Redis(**unix_kwargs(redis_settings.RedisDB.LOCK, decode_responses=True))
    connection = redis.Redis(**unix_kwargs(redis_settings.RedisDB.RQ))
    queue = Queue("fork-archive", connection=connection)
    assert not queue.count and not StartedJobRegistry(queue=queue).get_job_ids()
    assert not Worker.all(queue=queue), "The probe requires exclusive use of this disposable fork queue"
    inject_receiver_wait()

    class ProbeWorker(WepppyRqWorker):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, job_monitoring_interval=1, **kwargs)

    jobs = [enqueue_fork(queue, name) for name in ("stall-a", "stall-b", "healthy")]
    retention.reconcile_retention(runs, apply=True, rebuild_ledger=True, connection=lock)
    pool = WorkerPool([queue], connection=connection, num_workers=1, worker_class=ProbeWorker)
    prepare_containment()
    runner = multiprocessing.get_context("fork").Process(target=pool.start)
    try:
        runner.start()
        deadline = time.monotonic() + 100
        terminal = {"stopped", "finished", "failed"}
        while time.monotonic() < deadline and runner.is_alive():
            statuses = [job.get_status(refresh=True).value for job in jobs]
            if all(s in terminal for s in statuses):
                break
            time.sleep(0.1)
        statuses = [job.get_status(refresh=True).value for job in jobs]
        print("Fork outcomes", statuses, flush=True)
        assert statuses == ["stopped", "stopped", "finished"], [
            (job.id, job.exc_info) for job in jobs
        ]
        failed_ids = FailedJobRegistry(queue=queue).get_job_ids()
        for job in jobs[:2]:
            assert job.id in failed_ids
            meta = job.get_meta(refresh=True)
            assert meta["fork_stall"]["code"] == "fork_copy_stalled"
            assert meta["fork_stall"]["execution_id"] == meta["directory_lock_execution_id"]

        assert not queue.count and not StartedJobRegistry(queue=queue).get_job_ids()
        for job, outcome in zip(jobs, ("failed", "failed", "succeeded"), strict=True):
            planned = f"rq:fork:planned:{job.args[1]}"
            assert connection.hget(planned, "state") == outcome.encode()
            assert len(job.results()) == 1
        assert not lock.smembers(f"vector-upload-retention:{root.name}:rebuild-pending")
        assert not list((runs / ".vector-upload-rebuild-pending").glob("*.json"))
        target = Path(helpers.get_primary_wd(jobs[-1].args[1]))
        source = Path(helpers.get_primary_wd(jobs[-1].args[0]))
        assert (target / "000-output.bin").read_bytes() == (source / "000-output.bin").read_bytes()
        assert (target / EVIDENCE_DIR / "payload.upload").read_bytes() == EVIDENCE_CONTENT
        assert (target / EVIDENCE_DIR / "copy-source-receipt.json").read_bytes() == (
            source / EVIDENCE_DIR / "normalization.json"
        ).read_bytes()
        receipt = json.loads((target / EVIDENCE_DIR / "normalization.json").read_bytes())
        assert receipt["copied_from"]["project_identity"] == f"run:{jobs[-1].args[0]}"
        assert Ron.load_detached(str(target)).wd == str(target)
    finally:
        if runner.is_alive():
            runner.terminate()
            runner.join(timeout=5)
        cleanup_probe_children()
        for job in jobs:
            job.delete()
            connection.delete(f"rq:fork:planned:{job.args[1]}")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
