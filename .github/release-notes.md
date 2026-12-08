pgjob 0.1.0 is out.

This is the first public release. pgjob is a durable job queue for Python
applications that use asyncpg. Jobs live in PostgreSQL, so you enqueue one in
the same transaction as your own writes, and a rollback takes the job with it.

The library has run in production under its working name, rqueue, before this
release. It covers transactional enqueue, at-least-once delivery with fenced
leases, `dedupe_key` and `concurrency_key`, retries with backoff, timeouts and
cancellation, cron schedules that stay safe across replicas, queue-wide pause,
least-privilege roles scoped with row-level security, an `Admin` API with a CLI,
and a `RecordingQueue` for unit tests without a database. It needs Python 3.13+
and PostgreSQL 14+, and asyncpg is its only runtime dependency.

## Known problems

The migrations, and the NOTIFY channel their triggers use (`rqueue_<schema>`),
still carry the working name. A migration is checksummed once applied, so its
text cannot change. Nothing breaks because of this.

## What to do

```console
$ pip install pgjob
$ pgjob --database-url "$DATABASE_URL" migrate
```

The [readme](https://github.com/risinghq/pgjob#readme) has a full example, and
the [manual](https://github.com/risinghq/pgjob/tree/master/docs) covers each
feature. Report problems at https://github.com/risinghq/pgjob/issues.
