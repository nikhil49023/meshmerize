# Meshmerize robot workspace

ROS 2 Jazzy / Gazebo Harmonic controller and standalone ESP32 firmware for a
white-line maze robot. The bot uses the supplied SolidWorks STEP assembly from
`line-follower-robot-10.snapshot.1`, converted at its original dimensions.

The same C++ controller runs in ROS and on ESP32: calibrated six-channel
reflectance, PID line following, heading-controlled pivots, loop-aware graph
exploration, Dijkstra replay, separate dry/actual starts, match timers, restart
limits, red LED indication, input watchdogs and CRC route storage. The ROS
adapter uses wheel distance plus IMU heading. The training arena is a metric
reconstruction of the PDF drawing, not an organizer-supplied competition map.

The latest GUI match completed dry in 176.738 s, then stopped 32.018 s into
actual replay with `REPLAY_MISMATCH`. Its
[failure report and logs](reports/matches/20261008-210919-307877/SUMMARY.md)
are retained alongside earlier successful runs. Repeatable replay and physical
commissioning remain outstanding; see the
[60 RPM Hyderabad plan](docs/PERFORMANCE_IMPROVEMENT_PLAN.md).

The [complete documentation index](docs/README.md) links fresh-machine setup,
ROS commands and logs, controller architecture and algorithm, hardware/firmware
pin maps, bench measurements, chassis work, validation, troubleshooting and
development procedures. Start with [setup and operations](docs/SETUP_AND_OPERATIONS.md)
on another computer and [current validation limits](docs/VALIDATION_AND_LIMITATIONS.md)
before interpreting performance claims.

## Build and run

For the complete measured dry + actual simulation, including automatic handler
replacement at START:

```bash
cd /mnt/faststorage/MAZE
./scripts/build_workspace.sh
./scripts/run_match.sh --gui --record-images
```

Omit `--gui` for headless operation. Each run saves ROS bags, continuous CSV,
phase events and referee output under `reports/matches/`. Passing runs also
attempt trajectory-plot export.
See [exact commands, ROS node locations and log inspection](docs/END_TO_END_SIMULATION.md).

For manual START and replacement:

```bash
cd /mnt/faststorage/MAZE
./scripts/build_workspace.sh
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
ros2 launch meshmerize_bringup meshmerize.launch.py
```

In a second terminal, source the same workspace and request START:

```bash
cd /mnt/faststorage/MAZE
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
ros2 service call /meshmerize/start std_srvs/srv/Trigger '{}'
```

The first START begins dry. A detected finish stops with the red LED on and
waits. Replace the bot at START and issue START again to replay the saved route.
Gazebo and mission timers use simulation time by default. For explicit
simulation-only autostart/headless operation:

```bash
ros2 launch meshmerize_bringup meshmerize.launch.py \
  simulation_autostart:=true gz_args:='-r -s --headless-rendering'
```

In a second terminal with the same ROS/workspace environment:

```bash
ros2 topic echo /meshmerize/status
```

Use another similarly sourced terminal for the score stream:

```bash
ros2 topic echo /meshmerize/score
```

Use `simulation.launch.py` for Gazebo only or `autonomy.launch.py` for the bridge
and controller against an existing world. Launch arguments include `world`,
`gz_args`, `params_file`, `bridge_config`, `use_sim_time`, `simulation_autostart`
and `referee`. Root shell files remain compatibility wrappers for `scripts/`.
Rebuild after changing Python files or installed resources. No workspace-root
`PYTHONPATH` change is needed.

## ESP32

```bash
platformio run -d src/meshmerize_firmware
```

Target: original ESP32 Dev Module, six analogue channels, DIR/PWM motor driver,
quadrature encoders and optional MPU6050. Motor output is disabled by default
until wiring and encoder resolution are verified in `hardware_config.hpp`.
The firmware uses onboard START/CAL buttons and needs no ROS agent or wireless
connection. See [controller and commissioning guide](docs/CONTROLLER_AND_FIRMWARE.md)
before configuring or flashing physical hardware.

For the hostel-to-lab prototype workflow, use the [bench test guide](docs/BENCH_TEST_AND_PROTOTYPE.md).
It includes the L298 bench wiring diagram, independently gated diagnostic
firmware (`pio run -d src/meshmerize_firmware -e bench_esp32dev`), serial logging,
blank measurement sheets, controlled controller experiments and an adjustable
chassis layout. The printed height blocks are ready for fit trials; final motor
mounts and physical speed settings await measurements. Evidence is indexed in
[tonight’s report](reports/tonight/IMPLEMENTATION.md).

## Verify

```bash
./scripts/check_controller.sh
ros2 run meshmerize_simulation verify_simulation.py --gazebo \
  --output-dir reports/controller_validation/cad_simulation_final
ros2 run meshmerize_simulation verify_mission_gazebo.py
```

Tests cover the shared controller and real ROS-message adapter. The kinematic
fixture runs dry and actual; the Gazebo harness uses actual sensor images,
wheel odometry, IMU and dynamics in an isolated transport partition/DDS domain.
The [historical validation report](reports/controller_validation/VALIDATION.md)
records a completed 282.02 s Gazebo match, passing tests and ESP32 build.
The [current evidence review](docs/VALIDATION_AND_LIMITATIONS.md) also includes
later passing runs and the latest GUI replay failure; one passing run does not
establish repeatability.

## Workspace ownership

| Package | Content |
|---|---|
| `meshmerize_controller` | Dependency-free C++ logic, C ABI and host tests |
| `meshmerize_core` | ROS Python mission adapter, perception and odometry |
| `meshmerize_firmware` | PlatformIO ESP32 target and hardware configuration |
| `meshmerize_description` | CAD meshes, STEP reference, SDF and measurement manifest |
| `meshmerize_simulation` | Arena assets, worlds, independent referee, LED system and verification tools |
| `meshmerize_bringup` | Launch files and runtime YAML |

Documentation lives in `docs/`, evidence in `reports/`, helpers in `scripts/`.
Generated output belongs in root `build/`, `install/`, `log/`. See
[workspace structure](docs/WORKSPACE_STRUCTURE.md) and the preserved
[event assessment](reports/event_readiness/2026-10-08/ASSESSMENT.md).

PyTorch is available for PC training/ROS perception; this controller does not
need it. Standard PyTorch does not run directly in ESP32 Arduino firmware.
Small trained models would require a separate quantized embedded deployment.

The CAD envelope fits the 220 mm limit. Compilation and simulation do not
establish event readiness: physical wiring, motor/encoder/IMU calibration,
support geometry and real maze trials remain necessary. Dry restart
relocalization stops on ambiguous checkpoint signatures. The saved route is
shortest in the learned graph; unresolved or missed branches prevent a global
shortest-route guarantee.
