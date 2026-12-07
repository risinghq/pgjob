"""The public lease calls, driven the way a remote-worker broker drives them.

The broker claims a job for a worker in one request, and later requests carry
only the job id and the token. Each test rebuilds the lease from those two
values in a second ``Queue``, as a different API process would.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

import asyncpg
import pytest

from rqueue import Admin, Lease, LeaseLost, Queue, RetryPolicy
from rqueue.models import JobState


async def _claim_one(queue: Queue, task: str, *, lease_seconds: float = 60) -> Lease:
    async with queue.pool.acquire() as connection:
        leases = await queue.claim(
            connection,
            worker_id="remote-1",
            tasks=[task],
            lease_seconds=lease_seconds,
        )
    assert len(leases) == 1
    return leases[0]


async def test_another_process_finishes_a_job_from_its_id_and_token(
    queue: Queue, pool: asyncpg.Pool
) -> None:
    async with pool.acquire() as connection:
        job = await queue.enqueue(connection, task="render", payload={"n": 1})
    claimed = await _claim_one(queue, "render")
    assert claimed.job.id == job.id
    assert claimed.job.worker_id == "remote-1"

    broker = Queue(pool, name=queue.name)
    async with pool.acquire() as connection:
        lease = await broker.lease(connection, job_id=job.id, token=claimed.token)
        assert lease == claimed
        assert await broker.heartbeat(connection, lease, lease_seconds=60) is False
        done = await broker.complete(connection, lease)
        assert done.state is JobState.SUCCEEDED

        with pytest.raises(LeaseLost):
            await broker.lease(connection, job_id=job.id, token=claimed.token)


async def test_fail_retries_after_the_backoff_stored_on_the_job(
    queue: Queue, pool: asyncpg.Pool
) -> None:
    queue.declare_task(
        name="render",
        retry=RetryPolicy(max_attempts=3, initial_backoff=600, jitter=0),
    )
    async with pool.acquire() as connection:
        await queue.enqueue(connection, task="render")
    claimed = await _claim_one(queue, "render")

    # The broker never declared the task, so only the row knows the backoff.
    broker = Queue(pool, name=queue.name)
    before = datetime.now(UTC)
    async with pool.acquire() as connection:
        lease = await broker.lease(
            connection, job_id=claimed.job.id, token=claimed.token
        )
        job = await broker.fail(
            connection, lease, error_type="KernelError", message="diverged"
        )
    assert job.state is JobState.PENDING
    assert job.error_type == "KernelError"
    assert job.scheduled_at >= before + timedelta(seconds=599)


async def test_fail_without_retry_or_attempts_left_fails_for_good(
    queue: Queue, pool: asyncpg.Pool
) -> None:
    async with pool.acquire() as connection:
        await queue.enqueue(connection, task="render", max_attempts=2)
        await queue.enqueue(connection, task="render", max_attempts=1)
    first = await _claim_one(queue, "render")
    second = await _claim_one(queue, "render")
    last_attempt = first if first.job.max_attempts == 1 else second
    has_budget = second if last_attempt is first else first

    async with pool.acquire() as connection:
        refused = await queue.fail(
            connection, has_budget, error_type="Bad", message="bad", retry=False
        )
        spent = await queue.fail(
            connection, last_attempt, error_type="Flaky", message="flaky"
        )
    assert refused.state is JobState.FAILED
    assert spent.state is JobState.FAILED


async def test_fail_honours_an_explicit_retry_time(
    queue: Queue, pool: asyncpg.Pool
) -> None:
    async with pool.acquire() as connection:
        await queue.enqueue(connection, task="render")
    claimed = await _claim_one(queue, "render")
    retry_at = datetime.now(UTC) + timedelta(hours=2)
    async with pool.acquire() as connection:
        job = await queue.fail(
            connection,
            claimed,
            error_type="WorkerShutdown",
            message="stopped",
            retry_at=retry_at,
        )
    assert job.state is JobState.PENDING
    assert abs(job.scheduled_at - retry_at) < timedelta(seconds=1)


async def test_a_cancel_request_reaches_the_lease_holder(
    queue: Queue, pool: asyncpg.Pool, admin: Admin
) -> None:
    async with pool.acquire() as connection:
        job = await queue.enqueue(connection, task="render")
    claimed = await _claim_one(queue, "render")
    await admin.cancel_job(job.id)

    async with pool.acquire() as connection:
        assert await queue.heartbeat(connection, claimed, lease_seconds=60) is True
        cancelled = await queue.cancel(connection, claimed, reason="user asked")
    assert cancelled.state is JobState.CANCELLED


async def test_a_lapsed_lease_refuses_every_write(
    queue: Queue, pool: asyncpg.Pool
) -> None:
    async with pool.acquire() as connection:
        job = await queue.enqueue(connection, task="render", max_attempts=3)
    stale = await _claim_one(queue, "render", lease_seconds=0.2)
    await asyncio.sleep(0.5)
    async with pool.acquire() as connection:
        assert await queue.recover_expired_leases(connection) == [job.id]
    fresh = await _claim_one(queue, "render")
    assert fresh.token != stale.token

    async with pool.acquire() as connection:
        with pytest.raises(LeaseLost):
            await queue.lease(connection, job_id=job.id, token=stale.token)
        with pytest.raises(LeaseLost):
            await queue.heartbeat(connection, stale)
        with pytest.raises(LeaseLost):
            await queue.complete(connection, stale)
        with pytest.raises(LeaseLost):
            await queue.fail(connection, stale, error_type="E", message="m")
        with pytest.raises(LeaseLost):
            await queue.cancel(connection, stale, reason="r")
        current = await queue.lease(connection, job_id=job.id, token=fresh.token)
    assert current.job.attempt == 2
