# Complete dry and actual simulation

Run these commands from a terminal. The harness performs both phases without
manual intervention and retains the evidence in a new directory for each match.

```bash
cd /mnt/faststorage/MAZE
./scripts/build_workspace.sh
./scripts/run_match.sh --gui --record-images
```

`--gui` opens Gazebo. For a headless full match with the same physics and sensors:

```bash
cd /mnt/faststorage/MAZE
./scripts/run_match.sh --record-images
```

The wrapper sources ROS 2 Jazzy and the workspace overlay. It runs the installed
`meshmerize_simulation/verify_mission_gazebo.py` executable. No root-directory
`PYTHONPATH` modification is needed. A full run takes approximately five minutes
at real time; a slower machine can use `--wall-seconds 1200`. GUI mode requires
a working graphical display.

## ROS nodes and their source

| ROS node | Executable | Source / configuration |
|---|---|---|
| `/meshmerize_mission_runner` | `ros2 run meshmerize_core meshmerize_runner` | `src/meshmerize_core/meshmerize_core/meshmerize_runner.py`; registered in `src/meshmerize_core/setup.py` |
| `/meshmerize_referee` | `ros2 run meshmerize_simulation competition_referee.py` | `src/meshmerize_simulation/scripts/competition_referee.py` |
| `/meshmerize_bridge` | `ros_gz_bridge/parameter_bridge` | `src/meshmerize_bringup/launch/autonomy.launch.py`; mappings in `src/meshmerize_bringup/config/bridge.yaml` |
| `/meshmerize_match_harness` | `ros2 run meshmerize_simulation verify_mission_gazebo.py` | `src/meshmerize_simulation/scripts/verify_mission_gazebo.py`; recording helper `match_recording.py` |

The portable controller is
`src/meshmerize_controller/include/meshmerize_controller/controller.hpp`.
ROS loads it through `native_controller.py`; the ESP32 firmware uses the same
header. Gazebo runs as a separate process, with DiffDrive, IMU, camera,
ground-truth odometry and LED system plugins. Gazebo itself is not a ROS node.

```mermaid
flowchart LR
  G[Gazebo CAD / contacts / wheel limits] --> B[ROS-Gazebo bridge]
  B -->|camera, wheel odometry, IMU| M[Mission runner / shared controller]
  M -->|cmd_vel, red LED| B
  B --> G
  B -->|independent ground truth| R[Referee]
  M -->|status| R
  B --> H[Match harness / MCAP and CSV]
  M --> H
  R --> H
  H -->|START service and handler replacement| M
```

The harness's handler replacement operates through Gazebo's set-pose service.
It does not give truth coordinates or arena geometry to navigation.

## Automatic sequence and pass criteria

1. Create a separate Gazebo transport partition and ROS DDS domain. Existing
   simulations are left running.
2. Initialize recording and subscriptions, then launch the complete stack.
3. Wait for clock, camera, six reflectance channels, wheel odometry, IMU,
   ground truth, commands, mission status, LED and referee messages. Verify
   fresh sensor inputs and placement at START before requesting dry START.
4. Let the mission discover its graph and reach the finish. Confirm the dry
   finish independently through ground-truth position and the LED.
5. Replace the stopped robot at START through the simulator service. Wait for
   settled pose and fresh sensors. Request the second START and replay the
   route learned during dry.
6. Require completed actual replay, zero commands, LED on, true finish position,
   both phase START responses, route persistence, bounded wheel commands,
   match/actual deadlines and independently observed referee finish.
7. Close the stack and finalize the MCAP bag. A passing match attempts export of
   a measured trajectory plot; failed runs retain their logs without that plot.
   Remaining child processes or failed checks make the command exit nonzero.

Waiting for replacement counts against the 330 s match budget. Actual has a
150 s limit; dry over 180 s consumes the overall remaining allowance. Match
time freezes at completion, so recording and shutdown cannot inflate it.

`COMPLETED` alone cannot make the harness pass. Startup failures, controller
faults, invalid commands, lost ground contact, simulation/wall deadlines,
rejected START responses and interruption retain failure evidence. Ctrl-C
requests shutdown and returns exit code 130. Input/output locations and package
dependencies are checked before motion starts.

## Inspect the live run from a second terminal

Each run prints its output directory and writes `run_environment.sh`. The
default `reports/matches/latest` symlink points to the most recently started run.
Source its environment to join the harness's isolated DDS/Gazebo session:

```bash
cd /mnt/faststorage/MAZE
source reports/matches/latest/run_environment.sh
ros2 node list --no-daemon
ros2 topic echo /meshmerize/status
```

Other commands, in separate terminals with that same environment sourced:

```bash
ros2 topic echo /meshmerize/score
ros2 topic echo /meshmerize/reflectance --qos-reliability best_effort
ros2 topic hz /meshmerize_bot/downward_camera --use-sim-time
ros2 topic hz /imu/data --use-sim-time
ros2 topic info /odom --verbose
ros2 service list
```

Emergency bench stop:

```bash
ros2 service call /meshmerize/stop std_srvs/srv/Trigger '{}'
```

Stopping deliberately produces a failed match report and the harness closes its
stack. After normal completion the nodes exit; use the stored bag and reports
for inspection.

## Saved measurements

```bash
cd /mnt/faststorage/MAZE
cat reports/matches/latest/SUMMARY.md
cat reports/matches/latest/mission_results.json
tail -f reports/matches/latest/harness.log
tail -f reports/matches/latest/launch.log
source reports/matches/latest/run_environment.sh
ros2 bag info reports/matches/latest/bag
```

| Artifact | Content |
|---|---|
| `SUMMARY.md` | Timings, graph/route size, referee estimate, topic rates and every pass/fail check |
| `mission_results.json` | Final state, independent score, measured limits, input hashes, session scope and cleanup result |
| `telemetry.csv` | Status, local/truth pose, six reflectance readings, commands and left/right wheel targets |
| `ground_truth.csv` | Continuous received simulator pose and speed samples, with phase labels |
| `status.jsonl`, `score.jsonl` | Streaming mission and independent referee measurements |
| `events.jsonl`, `harness.log` | Readiness, START acknowledgements, phase/motion transitions, placement and progress |
| `launch.log`, `ros_logs/` | Gazebo/bridge/node console output and ROS logging files |
| `bag/` | MCAP with simulation timestamps, finalized `metadata.yaml` and QoS metadata |
| `session/session.json`, `session/route.bin` | Learned graph and CRC route snapshot |
| `inputs/`, `run_manifest.json` | Exact world/layout/mission/model/CAD manifest/hardware configuration and SHA-256 hashes |
| `first_sensor_frame.png`, phase images | Rendered sensor evidence |
| `match.png`, `match.svg` | Measured dry/actual paths and timing figure, when passing-run plot export succeeds |
| `failure.txt` | Exception details when an operation fails |

The default bag records `/clock`, `/cmd_vel`, `/odom`, `/imu/data`,
`/model/meshmerize_bot/odometry`, `/meshmerize/status`, `/meshmerize/score`,
`/meshmerize/reflectance` and `/meshmerize/finish_led`. `--record-images` adds
`/meshmerize_bot/downward_camera`; fast Zstd compression reduces disk use.
Without compression a full raw-image match would be approximately 0.8 GB.
`--no-bag` retains CSV/JSON logging while disabling MCAP.

Bag playback for offline inspection, after the match has exited:

```bash
source reports/matches/latest/run_environment.sh
ros2 bag play reports/matches/latest/bag
```

Use an offline observer for playback. Recorded velocity commands are replayed
too; do not run a live robot controller/driver in that playback domain.

## Short verification and custom fixtures

The smoke fixture is a straight line and finish pad, exercising the complete
dry/replacement/actual sequence in approximately 15–20 seconds:

```bash
./scripts/run_match.sh --smoke --record-images
./scripts/check_controller.sh
```

Use a new output path for a named run. Nonempty output directories are refused
so earlier evidence is preserved:

```bash
./scripts/run_match.sh --output-dir reports/matches/my-new-match --record-images
```

Custom worlds require their matching referee layout. The harness reads the
world name from SDF when selecting the placement service:

```bash
./scripts/run_match.sh --world /absolute/path/world.sdf \
  --layout /absolute/path/layout.json --params-file /absolute/path/mission.yaml
```

The custom world must provide the same robot name, topics, supported orthogonal
tape geometry and simulator systems as the packaged world. The layout is
external evaluation geometry, not a mission map.

## Hardware represented and remaining limits

This is software-in-the-loop with the supplied CAD assembly: measured wheel
radius/separation, moving wheel joints, contact dynamics, traction, speed and
acceleration limits, rendered six-channel reflectance, wheel odometry, IMU
heading, watchdogs, buttons/services, timing and the red LED. The shared
controller is the same source used by the independently compiled ESP32 target.

It is not a virtual ESP32 board or hardware-in-the-loop test. Gazebo DiffDrive
executes limited wheel targets; it does not reproduce the firmware's electrical
wheel PI loop, GPIO/ADC quantization, encoder pulse interrupt timing, battery
sag, real motor torque curves or driver electronics. Masses, support geometry,
friction and 60 rpm are provisional. The camera is a reflectance proxy.

The route is shortest in the learned graph. Unknown branches can conceal a
better route. Global shortest-path credit and ambiguous dry-checkpoint restart
remain limitations; the referee estimate is independent and may withhold
shortest-path credit even when the match completes. See the
[commissioning guide](CONTROLLER_AND_FIRMWARE.md) and
[validation evidence](../reports/controller_validation/VALIDATION.md).

## Manual launch, without the automatic handler

Use this only when you want to operate START and replacement yourself:

```bash
cd /mnt/faststorage/MAZE
source scripts/ros_environment.sh
source_workspace_overlay
export ROS_DOMAIN_ID=42
export GZ_PARTITION=meshmerize-manual
ros2 launch meshmerize_bringup meshmerize.launch.py
```

In another terminal, source the same overlay and export those same variables,
then call START:

```bash
ros2 service call /meshmerize/start std_srvs/srv/Trigger '{}'
```

The mission stops at `WAIT_ACTUAL` with its LED on. Replace the bot at START in
Gazebo, then call that same service again. Merely launching the stack or enabling
simulation autostart does not perform the handler replacement. Use
`run_match.sh` for the fully automated measured match.
