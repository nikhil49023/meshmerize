#!/usr/bin/env bash
set -e
source "$(dirname "${BASH_SOURCE[0]}")/ros_environment.sh"
source_workspace_overlay
exec ros2 launch meshmerize_bringup meshmerize.launch.py "$@"
