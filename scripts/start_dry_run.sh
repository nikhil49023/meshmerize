#!/usr/bin/env bash
# Visible dry exploration with a ROS bag; waits at the finish for actual START.
set -eo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/ros_environment.sh"
source_workspace_overlay
cd "$WORKSPACE_DIR"

dry_stamp="$(date +%Y%m%d-%H%M%S)-$$"
dry_output="$WORKSPACE_DIR/reports/matches/dry-$dry_stamp"
mkdir -p "$dry_output/session"
export ROS_DOMAIN_ID="${MAZE_DRY_DOMAIN:-71}"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export GZ_PARTITION="meshmerize-dry-$dry_stamp"
export ROS_LOG_DIR="$dry_output/ros_logs"
export RCUTILS_COLORIZED_OUTPUT=0

# The generated environment joins this run from another terminal.
{
  printf 'source %q\n' "$WORKSPACE_DIR/scripts/ros_environment.sh"
  printf 'source_workspace_overlay\n'
  printf 'export ROS_DOMAIN_ID=%q\n' "$ROS_DOMAIN_ID"
  printf 'export GZ_PARTITION=%q\n' "$GZ_PARTITION"
  printf 'export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST\n'
} > "$dry_output/run_environment.sh"
ln -sfn "$dry_output" "$WORKSPACE_DIR/reports/matches/latest-dry"
printf 'Dry run logs: %s\nSecond terminal: source %s/run_environment.sh\n' "$dry_output" "$dry_output"

ros2 bag record --output "$dry_output/bag" --storage mcap \
  --storage-preset-profile zstd_fast --use-sim-time --disable-keyboard-controls \
  --topics /clock /cmd_vel /odom /imu/data /model/meshmerize_bot/odometry \
  /meshmerize_bot/downward_camera /meshmerize/reflectance /meshmerize/status \
  /meshmerize/score /meshmerize/finish_led > "$dry_output/bag.log" 2>&1 &
dry_bag_pid=$!
cleanup_dry_bag() {
  trap - EXIT INT TERM
  kill -INT "$dry_bag_pid" 2>/dev/null || true
  wait "$dry_bag_pid" 2>/dev/null || true
}
trap cleanup_dry_bag EXIT

# Autostart begins DRY only. The mission remains stopped in WAIT_ACTUAL; this
# command performs no teleport and never presses the second START for you.
ros2 launch meshmerize_bringup meshmerize.launch.py \
  simulation_autostart:=true "session_directory:=$dry_output/session" \
  gz_args:='-r -v 1' "$@" 2>&1 | tee "$dry_output/launch.log"
