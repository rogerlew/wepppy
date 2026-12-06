"""Verify post-vendor native results and RQ timestamps against a completed candidate study."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def index(projects):
    cases = {}
    for project in projects:
        selection = json.loads((project / "validation-selection.json").read_text())
        key = (selection["station"], selection["map_unit"], selection["treatment"], project.name.endswith("witness"))
        if key in cases:
            raise ValueError(f"Duplicate project for {key}")
        cases[key] = (project, selection)
    if len(cases) != 45:
        raise ValueError(f"Expected 45 projects, got {len(cases)}")
    return cases


def job_times(logs, date):
    started, ended = {}, {}
    start = re.compile(r"^(\d\d:\d\d:\d\d).*default: .*\.run_wepp_rq\('([^']+)'\) \(([\da-f-]+)\)")
    end = re.compile(r"^(\d\d:\d\d:\d\d) Successfully completed .*\._log_complete_rq\('([^']+)'")
    job = re.compile(r"Job OK \(([\da-f-]+)\)")
    for path in logs:
        with path.open() as lines:
            for line in lines:
                if match := start.search(line):
                    started[match[2]] = (date + "T" + match[1] + "Z", match[3])
                if match := end.search(line):
                    next_line = next(lines)
                    if not (finished := job.search(next_line)):
                        raise ValueError(f"Missing final job ID in {path}")
                    ended[match[2]] = (date + "T" + match[1] + "Z", finished[1])
    return started, ended


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-projects", type=Path, nargs="+", required=True)
    parser.add_argument("--vendored-projects", type=Path, nargs="+", required=True)
    parser.add_argument("--utc-date", required=True, help="UTC date for this single-day run")
    parser.add_argument("--worker-logs", type=Path, nargs="+", required=True)
    parser.add_argument("--vendor-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    candidate, vendored = index(args.candidate_projects), index(args.vendored_projects)
    if candidate.keys() != vendored.keys():
        raise ValueError("Unmatched station, soil, management or witness")
    started, ended = job_times(args.worker_logs, args.utc_date)
    if not started.keys() == ended.keys() == {v[0].name for v in vendored.values()}:
        raise ValueError("Missing queue jobs")
    rows = []
    outputs = ["runs/p2.wq.dailyChemicals.txt", "output/loss_pw0.txt", "output/ebe_pw0.txt",
               *(f"output/H{hill}.{report}.dat" for hill in (1, 2, 3) for report in ("wat", "element"))]
    for key, (project, selection) in sorted(vendored.items()):
        previous = candidate[key][0]
        start, job = started[project.name]
        end, final_job = ended[project.name]
        if start >= end or job != selection["job"]:
            raise ValueError(f"Invalid queue history {project}")
        row = dict(project=project.name, candidate=previous.name, station=key[0], map_unit=key[1],
                   treatment=key[2], submitted_job=job, queue_start_utc=start, completion_job=final_job,
                   queue_complete_utc=end)
        for logs, suffix, role in [(["p1", "p2", "p3"], "_hill", "hillslope"), (["pw0"], "", "watershed")]:
            binary = args.vendor_dir / (selection["binary"] + suffix)
            expected = sha(binary)
            for log in logs:
                path = project / f"wepp/runs/{log}.err"
                text = path.read_text()
                match = re.findall(r'binary_path="([^"]+)" binary_sha256=([a-f\d]{64})', text)
                if match != [(f"/workdir/wepppy/wepp_runner/bin/{binary.name}", expected)]:
                    raise ValueError(f"Wrong executed binary {path}")
            row[role + "_sha256"] = expected
        for rel in outputs:
            if sha(previous / "wepp" / rel) != sha(project / "wepp" / rel):
                raise ValueError(f"Candidate and postvendor differ for {project}: {rel}")
        row["byte_identical_native_outputs"] = len(outputs)
        rows.append(row)
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
