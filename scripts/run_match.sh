#!/usr/bin/env bash
# End-to-end CAD match. All logs are retained; every run gets a fresh directory.
# --gui shows the same automatic dry/replacement/actual sequence in Gazebo.
set -e
source "$(dirname "${BASH_SOURCE[0]}")/ros_environment.sh"
source_workspace_overlay
cd "$WORKSPACE_DIR"
exec ros2 run meshmerize_simulation verify_mission_gazebo.py "$@"
