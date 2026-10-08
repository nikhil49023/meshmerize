#!/usr/bin/env bash
# Shared environment for workspace commands; source this file, do not execute it.
WORKSPACE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROS_SETUP="${MAZE_ROS_SETUP:-/opt/ros/jazzy/setup.bash}"
if [[ ! -f "$ROS_SETUP" ]]; then
  echo "ROS setup file does not exist: $ROS_SETUP" >&2
  return 1
fi
# ROS environment hooks can read unset variables.
source "$ROS_SETUP"
unset GTK_PATH GTK_EXE_PREFIX LOCPATH GIO_MODULE_DIR GSETTINGS_SCHEMA_DIR GTK_IM_MODULE_FILE GDK_BACKEND
export DISPLAY="${DISPLAY:-:1}"

source_workspace_overlay() {
  if [[ ! -f "$WORKSPACE_DIR/install/local_setup.bash" ]]; then
    echo "Build this workspace first: $WORKSPACE_DIR/scripts/build_workspace.sh" >&2
    return 1
  fi
  source "$WORKSPACE_DIR/install/local_setup.bash"
}
