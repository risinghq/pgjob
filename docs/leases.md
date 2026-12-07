# Leasing jobs without a Worker

`Worker` claims jobs, runs handlers and writes the outcome. A process that runs
the work somewhere else, such as an API server that hands jobs to remote
machines over HTTPS, uses the same calls on `Queue` directly. `Worker` is built
on them.

Each call takes a connection, like `enqueue`, so it can join the caller's
transaction.

| Call                                                  | Does                                                                  |
| ----------------------------------------------------- | --------------------------------------------------------------------- |
| `claim(connection, worker_id=, tasks=, limit=1, lease_seconds=30)` | leases up to `limit` due jobs and returns a `Lease` for each |
| `lease(connection, job_id=, token=)`                  | rebuilds the `Lease` that `token` holds                               |
| `heartbeat(connection, lease, lease_seconds=30)`      | extends the lease and returns whether cancellation was requested     |
| `complete(connection, lease)`                         | marks the job succeeded                                               |
| `fail(connection, lease, error_type=, message=, retry=True, retry_at=None)` | ends the attempt with an error, see below |
| `cancel(connection, lease, reason=)`                  | marks the job cancelled                                               |

A `Lease` is plain data: the `Job`, the `token` and `leased_until`. Hand the job
id and the token to the remote side, and rebuild the lease with `lease()` when
it reports back. Every call after the claim raises `LeaseLost` when the token is
no longer current: the job finished, or its lease expired and another attempt
took it. See [Delivery](delivery.md#leases).

```python
import uuid

from rqueue import Queue


async def report_success(queue: Queue, job_id: uuid.UUID, token: uuid.UUID) -> None:
    async with queue.pool.acquire() as connection, connection.transaction():
        lease = await queue.lease(connection, job_id=job_id, token=token)
        await queue.complete(connection, lease)
```

## Failing an attempt

`fail` with `retry=True` returns the job to `pending` while it has attempts
left. It runs again at `retry_at`, or after the backoff of the retry policy
stored on the job when `retry_at` is None. With `retry=False`, or on the last
attempt, the job fails for good. The returned job's `state` says which
happened.

The caller decides `retry`. `RetryPolicy.should_retry(exc, attempt=, max_attempts=)`
gives the same answer a `Worker` would, for a caller that holds the exception.

## Expired leases

A running `Worker` on the queue recovers expired leases on each tick. A process
that only uses `claim` calls `queue.recover_expired_leases(connection)` on a
timer, every few seconds. It returns the recovered job ids.
