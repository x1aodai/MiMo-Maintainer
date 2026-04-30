#!/usr/bin/env bash
set -euo pipefail
IMAGE=${1:-python:3.12-bookworm}
COMMAND=${2:-pytest -q}
docker run --rm -v "$PWD:/workspace" -w /workspace "$IMAGE" /bin/sh -lc "$COMMAND"
