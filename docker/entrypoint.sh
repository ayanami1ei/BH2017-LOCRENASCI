#!/bin/sh
set -eu

exec /opt/bh3/venv/bin/python -B -m packager "$@"
