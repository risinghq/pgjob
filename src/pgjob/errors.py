"""Exception hierarchy for pgjob.

Two families live here. `PgjobError` and its subclasses report failures of the
queue itself. `Retry`, `PermanentFailure`, and `CancelJob` are control-flow
signals a task handler raises to choose its own outcome.
"""

from __future__ import annotations

from datetime import datetime, timedelta

__all__ = [
    "AlreadyEnqueued",
    "CancelJob",
    "ConfigurationError",
    "JobNotFound",
    "LeaseLost",
    "MigrationError",
    "PermanentFailure",
    "PgjobError",
    "Retry",
    "ScheduleNotFound",
    "UnknownTask",
    "ValidationError",
]


class PgjobError(Exception):
    """Base class for every error raised by the queue itself."""


class ConfigurationError(PgjobError):
    """A queue, worker, or scheduler was constructed with invalid settings."""


class ValidationError(PgjobError):
    """A caller-supplied value violated a documented bound or shape."""


class AlreadyEnqueued(PgjobError):
    """An active job already holds the requested dedupe key.

    Raised only when the caller asked for ``on_conflict="raise"``; the
    alternative is ``on_conflict="return_existing"``.
    """

    def __init__(self, dedupe_key: str, queue: str, existing_job_id: object) -> None:
        super().__init__(
            f"queue {queue!r} already has an active job for dedupe key "
            f"{dedupe_key!r} (job {existing_job_id})"
        )
        self.dedupe_key = dedupe_key
        self.queue = queue
        self.existing_job_id = existing_job_id


class JobNotFound(PgjobError):
    """No job exists with the requested id."""


class ScheduleNotFound(PgjobError):
    """No periodic schedule exists with the requested name."""


class UnknownTask(PgjobError):
    """A task name has no registered handler on this worker."""


class LeaseLost(PgjobError):
    """The lease token presented for a write is no longer the current one.

    This is the fencing rejection: a worker that stalled past its lease expiry
    cannot overwrite the attempt that replaced it.
    """


class MigrationError(PgjobError):
    """The migration runner refused to apply or verify a migration."""


class Retry(Exception):
    """Raised by a handler to request another attempt at a chosen time."""

    def __init__(
        self,
        *,
        delay: float | timedelta | None = None,
        at: datetime | None = None,
        reason: str | None = None,
    ) -> None:
        if delay is not None and at is not None:
            raise ValueError("pass delay or at, not both")
        super().__init__(reason or "retry requested by handler")
        self.delay = delay
        self.at = at
        self.reason = reason


class PermanentFailure(Exception):
    """Raised by a handler to fail a job terminally without further retries."""


class CancelJob(Exception):
    """Raised by a handler to finalize its job as cancelled."""
