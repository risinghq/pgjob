# Contributing to pgjob

For a change that is not small, open an issue first and describe what you want
to change.

[docs/architecture.md](../docs/architecture.md) is the map of the code.

## Set up

[mise](https://mise.jdx.dev) installs the toolchain that `mise.toml` pins:
Python, uv, and PostgreSQL. PostgreSQL runs as a project-local cluster in
`.data/postgres`. Docker is not needed.

```console
$ mise run install    # uv sync --group dev
$ mise run db:start   # initialize .data/postgres on first run, start it, print its URL
```

Each worktree has its own cluster on a free port that the first `db:start` picks
and records. `mise run db:url` prints the URL, and `db:migrate` uses it.

## Checks

```console
$ mise run test              # fast suite, no database
$ mise run test-integration  # integration suite on a disposable database
$ mise run test-pipeline     # the master pipeline test only
$ mise run lint              # ruff check, ruff format --check, mypy --strict
$ mise run fix               # ruff check --fix, ruff format
$ mise run build             # build, then install the wheel in a fresh venv
$ mise run check             # lint, test and build
```

CI runs the same checks. The fast suite runs on Python 3.13, 3.14 and 3.15. The
integration suite runs against PostgreSQL 19.

Other database tasks:

```console
$ mise run db:stop    # stop the local cluster
$ mise run db:reset   # stop it and delete .data/postgres
```

## Tests

The fast suite needs no database. Integration tests are marked
`pytest.mark.integration` and are excluded from the default run.

`scripts/integration.sh` runs the integration suite:

1. Creates a database named `pgjob_integration_<timestamp>_<pid>`.
2. Runs `pgjob migrate` against it as the database owner.
3. Provisions a role with the `produce` and `consume` capabilities on the queue
   `scoped`. The tests that exercise least-privilege behavior connect as this
   role.
4. Runs `pytest -m integration`.
5. Drops the database and the role on exit, also when the tests fail. A cluster
   the script started itself is stopped and deleted instead.

Paths after the script name go to pytest. Put other pytest options after `--`:

```console
$ bash scripts/integration.sh tests/integration/test_master_pipeline.py
$ bash scripts/integration.sh -- tests/integration/test_operations.py -k 0010
```

By default every run starts its own PostgreSQL cluster in a temporary directory
on a free port and removes it on exit, so runs never share a server and any
number of them can run at once. One test stops and starts that cluster to check
that a database restart only delays work. To use another server, set
`PGJOB_DATABASE_URL` to a URL whose user can create databases and roles. The
script then starts no cluster, and that test is skipped. CI does this with a
PostgreSQL service container.

The master pipeline test
([`tests/integration/test_master_pipeline.py`](../tests/integration/test_master_pipeline.py))
walks one job lifecycle in a single run and checks the stored state after each
step. Run it after a change to claiming, leases, or the scheduler.

## Migrations

A migration file cannot be edited once released, because its checksum is
recorded. Add a new numbered file instead.

A migration that breaks a statement the previous release's workers still run
must refuse while they run. 0005, 0008, and 0010 do this in SQL. Test it with
the previous release's heartbeat statement, as the tests for those migrations in
[`tests/integration/test_operations.py`](../tests/integration/test_operations.py)
do. [Migrations](../docs/migrations.md#running-processes) describes what an
operator does when one refuses.

## Releasing

A pushed `v*` tag publishes a release. `.github/workflows/release.yml` runs CI,
checks the tag against the package version, builds and smoke-installs the wheel,
publishes it to PyPI through trusted publishing (environment `pypi`), then
creates the GitHub Release.

1. Set `version` in `pyproject.toml` and run `uv lock`.
2. Rewrite `.github/release-notes.md` for this release. Its first line must be
   `pgjob X.Y.Z is out.`, or the workflow stops before it builds. GitHub appends
   its generated change list below it.
3. Run `mise run check` and `mise run verify:release`, then merge.
4. Tag the merged commit and push the tag:

   ```console
   $ git tag -s vX.Y.Z -m "pgjob X.Y.Z"
   $ git push origin vX.Y.Z
   ```
