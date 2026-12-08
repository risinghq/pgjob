#!/usr/bin/env bash
# Install the built wheel into a fresh environment, away from this checkout, and
# check what a user gets: the version, the type marker, the migrations and the CLI.

set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "usage: $0 DIST_DIR" >&2
  exit 2
fi

dist_dir=$(cd "$1" && pwd -P)
wheels=("$dist_dir"/pgjob-*.whl)
if [ ! -f "${wheels[0]}" ]; then
  echo "no pgjob wheel in $dist_dir" >&2
  exit 1
fi

check_dir=$(mktemp -d)
trap 'rm -rf "$check_dir"' EXIT
cd "$check_dir"

uv venv --quiet --python python "$check_dir/env"
env -u PYTHONPATH uv pip install --quiet --python "$check_dir/env/bin/python" "${wheels[0]}"

env -u PYTHONPATH "$check_dir/env/bin/python" -c '
from importlib.metadata import version
from importlib.resources import files

import pgjob

assert pgjob.__version__ == version("pgjob"), pgjob.__version__
package = files("pgjob")
assert package.joinpath("py.typed").is_file(), "py.typed is missing"
migrations = sorted(
    entry.name for entry in package.joinpath("migrations").iterdir()
    if entry.name.endswith(".sql")
)
assert migrations and migrations[0].startswith("0001_"), migrations
'
"$check_dir/env/bin/pgjob" --help >/dev/null
