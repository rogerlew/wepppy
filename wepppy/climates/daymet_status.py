"""Route Daymet progress to the active climate build, including spawned pixel workers."""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import logging

from redis.exceptions import RedisError

from wepppy.nodb.status_messenger import StatusMessenger


@dataclass(frozen=True)
class DaymetJobStatus:
    channel: str
    job_id: str
    pixel: int | None = None

    def publish(self, message: str) -> None:
        label = "Daymet" if self.pixel is None else f"Daymet pixel {self.pixel}"
        try:
            StatusMessenger.publish(self.channel, f"rq:{self.job_id} {label} {message}")
        except RedisError:
            logging.getLogger(__name__).warning("Could not publish Daymet request progress")


active_daymet_job: ContextVar[DaymetJobStatus | None] = ContextVar("daymet_job", default=None)


@contextmanager
def daymet_job_status(target: DaymetJobStatus | None):
    token = active_daymet_job.set(target)
    try:
        yield
    finally:
        active_daymet_job.reset(token)


class DaymetUnavailableError(RuntimeError):
    """ORNL could not serve the Daymet request after retries."""

    user_message = "Daymet is unavailable. Please retry the climate build later."
