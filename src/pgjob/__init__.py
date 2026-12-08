"""pgjob -- a durable PostgreSQL task queue for applications that use asyncpg.

Its defining feature is transactional enqueueing: an application inserts its own
rows and enqueues a job through the *same* ``asyncpg.Connection`` and the same
PostgreSQL transaction, so a rollback takes the job with it.

Importing this package opens no connection and creates no schema. Migrations
run only from the ``pgjob`` CLI or an explicit call to
:func:`pgjob.migrations.migrate`.

Delivery is **at least once**. A handler may run again after a crash, a lease
expiry, or an ambiguous network failure, so handlers and their external side
effects must be idempotent. pgjob does not offer exactly-once execution.
"""

from __future__ import annotations

from importlib.metadata import version as _distribution_version

from pgjob.admin import Admin
from pgjob.connection import Connection, ConnectionSource
from pgjob.context import TaskContext
from pgjob.cron import CronExpression
from pgjob.errors import (
    AlreadyEnqueued,
    CancelJob,
    ConfigurationError,
    JobNotFound,
    LeaseLost,
    MigrationError,
    PermanentFailure,
    PgjobError,
    Retry,
    ScheduleNotFound,
    UnknownTask,
    ValidationError,
)
from pgjob.health import Readiness, check_readiness
from pgjob.metrics import LoggingMetricsSink, MetricsSink, NullMetricsSink
from pgjob.models import (
    Attempt,
    Job,
    JobRequest,
    JobState,
    Lease,
    QueuePause,
    QueueStats,
    Schedule,
)
from pgjob.queue import Queue
from pgjob.retry import RetryPolicy
from pgjob.scheduler import Scheduler, ScheduleSpec
from pgjob.tasks import PayloadDecoder, TaskDeclaration, TaskHandler, TaskRegistration
from pgjob.worker import Worker

__version__ = _distribution_version("pgjob")

__all__ = [
    "Admin",
    "AlreadyEnqueued",
    "Attempt",
    "CancelJob",
    "ConfigurationError",
    "Connection",
    "ConnectionSource",
    "CronExpression",
    "Job",
    "JobNotFound",
    "JobRequest",
    "JobState",
    "Lease",
    "LeaseLost",
    "LoggingMetricsSink",
    "MetricsSink",
    "MigrationError",
    "NullMetricsSink",
    "PayloadDecoder",
    "PermanentFailure",
    "PgjobError",
    "Queue",
    "QueuePause",
    "QueueStats",
    "Readiness",
    "Retry",
    "RetryPolicy",
    "Schedule",
    "ScheduleNotFound",
    "ScheduleSpec",
    "Scheduler",
    "TaskContext",
    "TaskDeclaration",
    "TaskHandler",
    "TaskRegistration",
    "UnknownTask",
    "ValidationError",
    "Worker",
    "__version__",
    "check_readiness",
]
