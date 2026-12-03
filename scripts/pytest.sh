#!/usr/bin/env bash
# Pytest with the pip-installed Home Assistant from the devcontainer.
set -e
cd "$(dirname "$0")/.."
export PYTHONPATH="${PYTHONPATH:+$PYTHONPATH:}${PWD}/custom_components"
exec python3 -m pytest tests "$@"
