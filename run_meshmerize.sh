#!/usr/bin/env bash
# Compatibility entry point; canonical helpers live in scripts/.
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/scripts/run_meshmerize.sh" "$@"
