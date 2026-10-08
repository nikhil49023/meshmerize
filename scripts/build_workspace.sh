#!/usr/bin/env bash
set -e
source "$(dirname "${BASH_SOURCE[0]}")/ros_environment.sh"
cd "$WORKSPACE_DIR"
export COLCON_DEFAULTS_FILE="${COLCON_DEFAULTS_FILE:-$WORKSPACE_DIR/.colcon/defaults.yaml}"
exec colcon build --base-paths src "$@"
