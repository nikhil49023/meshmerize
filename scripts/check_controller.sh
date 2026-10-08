#!/usr/bin/env bash
# Reproducible host checks. Firmware compilation is a separate PlatformIO step.
set -e
source "$(dirname "${BASH_SOURCE[0]}")/ros_environment.sh"
source_workspace_overlay
cd "$WORKSPACE_DIR"
colcon test --packages-select meshmerize_controller meshmerize_core meshmerize_simulation meshmerize_firmware --python-testing pytest
colcon test-result --verbose
ros2 run meshmerize_simulation verify_controller.py --output-dir reports/controller_validation/kinematic_final
