# Setup, operation and troubleshooting

Run project commands from the cloned workspace root in a Bash terminal. Paths
below work with a clone named `meshmerize`; the original machine uses
`/mnt/faststorage/MAZE`. This guide was checked against the current scripts and
installed Jazzy workspace. A clean-machine installation was not repeated as
part of this documentation update.

## Supported environment

| Item | Project target |
|---|---|
| Operating system | Ubuntu 24.04 LTS; recorded host is 24.04.5 |
| ROS | ROS 2 Jazzy |
| Simulator | Gazebo Harmonic / `gz-sim8`, with `ros_gz` bridge |
| Host toolchain | C++17, CMake, colcon, distro `/usr/bin/python3` |
| Physical target | Original ESP32 Dev Module, Arduino through PlatformIO |
| Firmware platform | `espressif32@7.0.1`, pinned in `platformio.ini` |
| Optional asset tools | OpenSCAD for the study chassis; Blender for development rendering |

Jazzy on Ubuntu Noble and Harmonic are the standard pairing described by the
[official Gazebo ROS installation guide](https://gazebosim.org/docs/harmonic/ros_installation/).
Use the [official ROS Jazzy installation guide](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)
to configure UTF-8 locale, Ubuntu Universe and the ROS apt repository. Its
[repository setup source](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Installation/_Apt-Repositories.rst)
documents the maintained `ros2-apt-source` package. Do that before the following
apt commands; these commands do not configure the ROS repository themselves.

```bash
sudo apt update
sudo apt install ros-jazzy-desktop ros-jazzy-ros-gz ros-dev-tools \
  ros-jazzy-cv-bridge ros-jazzy-rosbag2-storage-mcap \
  build-essential cmake git python3-setuptools python3-pytest \
  python3-numpy python3-opencv python3-yaml python3-matplotlib \
  python3-pil python3-serial python3-venv
source /opt/ros/jazzy/setup.bash
```

Use the ROS-provided Harmonic packages for this pairing. Do not mix in a
different Gazebo generation to satisfy the `gz-sim8` build dependency.
Rendering still requires working GPU drivers or a working software renderer;
headless camera tests need a render context even without a GUI window.

## Clone, resolve dependencies and build

The GitHub repository requires an account with access while it remains private.
Use your normal Git credential setup; credentials do not belong in project files.

```bash
git clone https://github.com/nikhil49023/meshmerize.git
cd meshmerize
source /opt/ros/jazzy/setup.bash
```

Initialize rosdep only on a machine where it has not already been initialized:

```bash
sudo rosdep init
```

Then resolve dependencies declared by the six package manifests:

```bash
rosdep update
rosdep install --from-paths src --ignore-src --rosdistro jazzy -y
./scripts/build_workspace.sh
source install/local_setup.bash
ros2 pkg executables meshmerize_core
ros2 pkg executables meshmerize_simulation
```

The mission entry should include `meshmerize_runner`. Simulation entries include
`verify_mission_gazebo.py`, `competition_referee.py` and the verification/tools
listed in the package's CMake file. Build output goes to root `build/`,
`install/` and `log/`; these directories are ignored by Git. Runtime model/config
paths are resolved from installed package shares through the ament index.

The build wrapper selects `.colcon/defaults.yaml`, enables symlink installation
and selects `/usr/bin/python3` for CMake. Keep ROS Python separate from pyenv,
Conda or an unrelated virtual environment. After changing installed YAML,
launch files, assets, entry points or native C++ code, rebuild before running.

For a custom Jazzy underlay, set `MAZE_ROS_SETUP` to its setup file before calling
the wrappers. No workspace-root `PYTHONPATH` modification is needed.

## First checks and a complete match

Start with host checks, then the short straight-line contact fixture:

```bash
./scripts/check_controller.sh
./scripts/run_match.sh --smoke --record-images
```

The first command runs package tests and a planar dry/actual fixture. Its fixed
planar evidence path is `reports/controller_validation/kinematic_final`; use the
[development guide](DEVELOPMENT_AND_MAINTENANCE.md) to select a fresh path when
preserving a separate comparison. The smoke test exercises ROS/Gazebo sensing,
both START requests, replacement, finish and cleanup on a simple layout. It
does not exercise the complete maze's branching or replay reliability.

Run the full measured maze with the default installed profile:

```bash
./scripts/run_match.sh --gui --record-images
```

For the experimental turn-only profile used in the latest GUI run:

```bash
./scripts/run_match.sh --gui --record-images \
  --params-file src/meshmerize_bringup/config/tonight_candidate.yaml
```

**The candidate is experimental:** its latest GUI actual run failed. Neither
profile has established physical or competition readiness. The current model
retains reference-CAD 49.79 mm wheels and a provisional 0.15642 m/s wheel cap;
it has not been calibrated to the team's reported 67 mm wheels.

Omit `--gui` for headless operation. Use `--wall-seconds 1200` if the computer
cannot complete the match within the default 600 s host wall-time allowance.
This changes the watchdog allowance, not the controller's simulation-time
match budget or robot speed. Default output is a new timestamped directory:

```bash
./scripts/run_match.sh --record-images --wall-seconds 1200
./scripts/run_match.sh --help
```

The wrapper performs readiness checks, dry START, finish confirmation, automatic
set-pose replacement at START, actual START, recording and process cleanup.
Exit zero means its defined checks passed, not that a global shortest route or
physical readiness was proved. The [validation guide](VALIDATION_AND_LIMITATIONS.md)
explains those distinctions. Ctrl-C retains an interrupted/failed report.

For dry-only operation, use `./scripts/start_dry_run.sh`. It records a dry run
and displays its session environment; it does not automatically replace the
robot or run actual. For manual operation use the exact two-terminal procedure
in [the full simulation guide](END_TO_END_SIMULATION.md).

## Observe and retain results

The automatic harness isolates each run in a ROS DDS domain and Gazebo
partition. Join the printed environment from another terminal while it runs:

```bash
source reports/matches/latest/run_environment.sh
ros2 node list --no-daemon
ros2 topic echo /meshmerize/status
```

After completion:

```bash
cat reports/matches/latest/SUMMARY.md
cat reports/matches/latest/mission_results.json
ros2 bag info reports/matches/latest/bag
```

The bag command needs the ROS environment sourced. MCAP exists unless
`--no-bag` was selected. For independent analysis, choose the actual dated
directory and a fresh analysis directory, rather than copying the `latest`
pointer into a published report:

```bash
source scripts/ros_environment.sh
source_workspace_overlay
ros2 run meshmerize_simulation analyze_match.py \
  reports/matches/20261008-210919-307877 \
  --output-dir reports/analysis/latest-gui-review
```

This reads the preserved failure; it does not launch a robot. The analysis tool
writes its output directory, so choose a new name for subsequent comparisons.
See [saved measurements](END_TO_END_SIMULATION.md#saved-measurements) for artifact
schemas, topic commands, bag playback and emergency stop. Treat absolute paths
inside historical manifests and `run_environment.sh` as records of the original
host; regenerate a run environment on a different clone.

## Build the standalone firmware

Install PlatformIO Core in its separate user environment using the
[vendor installation procedure](https://docs.platformio.org/en/latest/core/installation/methods/installer-script.html).
For the standard installer location, expose the shell commands:

```bash
export PATH="$HOME/.platformio/penv/bin:$PATH"
platformio --version
platformio run -d src/meshmerize_firmware -e esp32dev
platformio run -d src/meshmerize_firmware -e bench_esp32dev
```

These are compilation commands only. A colcon build does not automatically
compile PlatformIO firmware. Uploading and operating hardware requires the
target-specific wiring and measurement gates in the
[hardware guide](HARDWARE_AND_FIRMWARE.md). The mission and bench pin maps differ;
the mission's current DIR/PWM backend is incompatible with a raw L298 EN/two-IN
interface. Keep the verification flags false until the actual circuits have
been checked.

## Troubleshooting

| Symptom | Check and next step |
|---|---|
| `/opt/ros/jazzy/setup.bash` missing | Install Jazzy on supported Ubuntu or point `MAZE_ROS_SETUP` to the intended Jazzy underlay |
| `Package ... not found` / missing mission entry | Build from workspace root, source `install/local_setup.bash`, check `ros2 pkg prefix meshmerize_core`; inspect `log/latest_build/` |
| `rclpy`, `cv_bridge` or native library import failure | Leave unrelated Python environments, use distro Python, resolve package dependencies and rebuild controller/core; inspect the actual traceback |
| `gz-sim8` / vendor CMake package missing | Check the Jazzy/Harmonic apt pairing and rosdep result; this project does not target Gazebo Classic |
| GUI cannot connect to display | Check the current terminal's `DISPLAY` and graphical session; the wrapper defaults to `:1` only when unset. Use headless mode if appropriate |
| Headless image readiness times out | Inspect `launch.log` for EGL/render errors, verify a render context and driver installation, then reproduce with GUI to distinguish sensing from rendering |
| No nodes visible in observer terminal | Source that run's `run_environment.sh`; another DDS domain or Gazebo partition is a separate session. Use `--no-daemon` for node listing |
| Sim clock stays still | Check Gazebo is running and unpaused; launch defaults include `-r`. Simulation-time mission progress depends on `/clock` |
| START rejected | Read the service response/status, verify fresh configured inputs, ordinary start line, correct phase and settled placement; do not force motion through a rejected readiness check |
| Nonempty output directory rejected | Choose a fresh `--output-dir`; preserve existing match evidence |
| `REPLAY_MISMATCH` | Read expected/observed node, ports, distance and `failed_checks` in status/results; compare telemetry and route snapshot. Do not suppress validation to manufacture a pass |
| `TURN_TIMEOUT` or line recovery fault | Inspect motion state, yaw, reflectance and wheel commands; check sensor/geometry assumptions before tuning feedback |
| Wall deadline despite enough simulation time | Inspect real-time factor and CPU/render load; raise `--wall-seconds` for slow execution, keeping the same simulated constraints |
| Bag plugin error / no metadata | Check MCAP dependency, disk space and finalization logs; interrupted runs may retain partial artifacts. Use `--no-bag` only when intentionally disabling bags |
| Firmware builds but cannot ARM/move | Verify the selected target, its wiring flags and required counts/calibration; disabled output is expected with unchecked hardware |

For a bug report, retain the command, Git revision, dated output directory,
`SUMMARY.md`, `mission_results.json`, `launch.log` and input manifest. Include
physical measurements only when actually taken. The latest known replay fault
and the physical bring-up work are listed in
[validation and release gates](VALIDATION_AND_LIMITATIONS.md).
