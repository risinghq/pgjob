#!/usr/bin/env bash
# Check that the release tag, the package version and the release notes agree.
# Reads the tag from RELEASE_TAG, for example v0.1.0. Without it, checks the
# release notes against the version in pyproject.toml.

set -euo pipefail

cd "$(dirname -- "${BASH_SOURCE[0]}")/.."

version=$(uv run --locked python -c 'from importlib.metadata import version; print(version("pgjob"))')
tag=${RELEASE_TAG:-v$version}

if [ "${tag#v}" != "$version" ]; then
  echo "tag $tag does not match the package version $version" >&2
  exit 1
fi

expected="pgjob $version is out."
first_line=$(head -n 1 .github/release-notes.md)
if [ "$first_line" != "$expected" ]; then
  echo "first line of .github/release-notes.md is '$first_line', expected '$expected'" >&2
  exit 1
fi
