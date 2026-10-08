#!/usr/bin/env bash
set -e
source "$(dirname "${BASH_SOURCE[0]}")/ros_environment.sh"
source_workspace_overlay
# shlex.join preserves argument boundaries for the launch file's shlex.split.
GZ_ARGS="$(python3 -c 'import shlex, sys; print(shlex.join(["-r", "-v", "3", *sys.argv[1:]]))' "$@")"
exec ros2 launch meshmerize_bringup simulation.launch.py "gz_args:=$GZ_ARGS"
