# Controller, CAD model and firmware

The CAD source is `/home/nikhil/Downloads/line-follower-robot-10.snapshot.1/Line Follower/Assem2.STEP`.
It contains mechanical geometry and four renders, with no controller code or
training data. The original STEP is preserved under the description model's
`reference/` directory. Its SHA-256, axis conversion, wheel measurements and
19 exported part instances are in `cad_manifest.json`.

The measured CAD envelope is **183.40 × 174.40 × 74.40 mm**. Wheel radius is
24.895 mm and wheel separation is 153.40 mm. The assembly is converted from
millimetres into metres without scaling to fit the rules. The simulator adds
a small LED, an IMU and a diagnostic camera, plus provisional contact geometry.
Masses, centre of mass, inertia, friction, 60 rpm motor speed and the 6 mm ball
support 20 mm ahead of the axle are assumptions. They are not CAD measurements.
The provisional body centre of mass is 10 mm ahead of the axle, inside the
wheel/support contact triangle. Measure the real support and mass distribution.

## Where the logic lives

| File | Responsibility |
|---|---|
| `src/meshmerize_controller/include/meshmerize_controller/controller.hpp` | Portable PID, motor limits, graph, exploration, replay, timers, faults, CRC route persistence |
| `src/meshmerize_controller/src/controller_api.cpp` | Small C ABI for Python |
| `src/meshmerize_core/meshmerize_core/native_controller.py` | Typed native-library ownership and telemetry |
| `src/meshmerize_core/meshmerize_core/meshmerize_runner.py` | Fresh ROS inputs, services, button edges, independent watchdog and session files |
| `src/meshmerize_core/meshmerize_core/qtr_emulator.py` | Six calibrated reflectance channels from the diagnostic camera |
| `src/meshmerize_core/meshmerize_core/odometry.py` | Wheel distance integrated with IMU heading |
| `src/meshmerize_firmware/src/main.cpp` | ADC, MPU6050, quadrature encoders, wheel PID, buttons, NVS and radio shutdown |
| `src/meshmerize_firmware/include/hardware_config.hpp` | Wiring, measured hardware constants and motor enable gate |
| `src/meshmerize_simulation/scripts/competition_referee.py` | Independent simulator scoring estimate using ground truth |

The previous Python PID, route-reduction navigator and embedded referee were
replaced. A copy of the previous source, scripts and documents is preserved in
`/mnt/faststorage/maze-before-controller-20261008-105111/`. Historical assessment
scripts describe that prototype and are not tests of the replacement.

## Sensor-to-motor logic

```mermaid
flowchart LR
  S[Six reflectance channels] --> P[Calibration and feature extraction]
  E[Wheel encoders] --> O[Local odometry]
  I[IMU heading] --> O
  P --> C[Shared controller]
  O --> C
  C --> G[Learned graph and Dijkstra route]
  G --> C
  C --> M[Bounded differential wheel targets]
  M --> W[Wheel speed control / Gazebo DiffDrive]
  C --> L[Phase, red LED, diagnostics]
```

White reflectance is normalized separately for each physical channel. Either
analogue polarity is supported. The lateral weighted error is positive when
tape is on the left, so a positive angular command turns left. Uniform middle
grey is rejected as insufficient tape evidence. PID uses a filtered derivative
and bounded integral; combined wheel-speed saturation preserves curvature.

Ordinary tape arms junction detection. Branch detection triggers a forward
probe that brings the drive axle to a junction while collecting side exits.
After a turn, arming from ordinary tape prevents repeated detection of the old
junction and also handles edges shorter than the normal clearance distance.
Dead ends use an earlier stop to leave room for the swept wheel/support
envelope, including when turning near a board edge. Short learned return edges
can use odometry and remembered junction ports when the forward sensor is
already beyond the junction. Pivots begin after
a 300 ms default braking interval, use measured heading, and have a finite timeout.
The ROS motion controls `probe_speed_ratio`, `turn_gain`, `turn_maximum_rate` and
`turn_brake_seconds` permit isolated experiments; defaults preserve the nominal
speed/wheel limits. Junction arming requires centered tape and aligned heading.
During clearing, a known long edge rejects immediate recrosses of the previous
junction; short known edges retain early-arrival handling. Status JSON includes
`replay_validation` after a replay landmark check, with observed/expected ports
and distances and a failure bitmask (1 topology, 2 ports, 4 distance).
See [the lab guide](BENCH_TEST_AND_PROTOTYPE.md) for the separate L298 bench
target and its pin map. It is not interchangeable with mission DIR/PWM wiring.
Line loss is recovered for a bounded interval; stale/invalid inputs stop.

All-white readings are only a finish candidate. A finish needs continuous
white observations over 75 mm of travel, with the axle entering the pad. A
30 mm cross cannot satisfy that distance condition. A nonmoving cached image
cannot confirm a finish. ROS processes each camera frame once.

Nodes store local coordinates, observed cardinal exits and reciprocal weighted
edges. Nearby revisits close loops; ambiguous merges and inconsistent edges
stop with a fault. Unknown ports are explored in left/straight/right/back
order. Once a cycle closes, Dijkstra routes to a remaining frontier rather than
following the same loop indefinitely. Capacity is bounded at 128 nodes.

At the first dry finish, Dijkstra saves the shortest route **in the learned
graph**. Unexplored exits can conceal a shorter route. The global shortest
certificate remains false in that case; the simulator referee uses its own
geometry and measured trajectory for credit. No checkpoint coordinates or
arena map are supplied to the controller.

During actual replay, each expected junction must match the learned exits and
the measured edge distance (35 mm plus 10% of edge length by default). A match
corrects accumulated translational odometry. An unexpected signature or
distance stops with `REPLAY_MISMATCH`; actual replay does not add new map nodes.
This remains relative onboard localization, with no simulator ground-truth
position supplied to the robot.

## Match lifecycle

```mermaid
stateDiagram-v2
  [*] --> READY_DRY
  READY_DRY --> DRY: START
  DRY --> WAIT_ACTUAL: confirmed finish / motors stopped / LED on
  WAIT_ACTUAL --> ACTUAL: handler places at START, then START
  ACTUAL --> COMPLETED: learned route and confirmed finish / LED on
  DRY --> RESTART_WAIT: restart request
  ACTUAL --> RESTART_WAIT: restart request
  RESTART_WAIT --> DRY: unique autonomous relocalization + START
  RESTART_WAIT --> ACTUAL: replacement at START + START
  DRY --> FAULT: invalid or stale input, failed turn/map
  ACTUAL --> FAULT: invalid or stale input, failed turn/map
  FAULT --> RESTART_WAIT: restart request within allowance
```

Dry and actual clocks are separate. The overall 330 s budget starts with the
first dry START; actual also has a 150 s limit. Dry over 180 s consumes the
remaining actual allowance through the overall limit. Waiting between phases
and restart placement consume match time. At most three restart requests are
accepted. A restart never resets a phase clock. Deadlines advance even without
a new camera frame. Completion stops all motion and latches the red LED.

An actual restart starts replay at START. Dry restarts need autonomous
relocalization because the checkpoint identity is not painted on the track.
This implementation resumes only for a unique learned exit signature and
orientation. Symmetric/repeated signatures remain stopped. **General dry
checkpoint restart support is not established**; additional observations or
a richer autonomous localization method are needed for ambiguous arenas.

CRC-protected route snapshots are target/compiler-specific, not a portable
ROS-to-ESP32 wire protocol. The competition adapters do not import an external
route or resume a match clock after power loss. ROS stores `session.json` and
`route.bin` in `~/.local/state/meshmerize/` by default. Firmware saves calibration
and the dry route in ESP32 NVS; navigation continues from live RAM.

## ROS/Gazebo operation

Build from the workspace root and source the overlay:

```bash
./scripts/build_workspace.sh
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
ros2 launch meshmerize_bringup meshmerize.launch.py
ros2 service call /meshmerize/start std_srvs/srv/Trigger '{}'
```

Gazebo and the controller use `/clock` by default. Real hardware adapters use
wall/monotonic time. A ROS steady-clock watchdog stops stale inputs even when
simulation time pauses. Simulation autostart is explicit:

```bash
ros2 launch meshmerize_bringup meshmerize.launch.py \
  simulation_autostart:=true gz_args:='-r -s --headless-rendering'
ros2 topic echo /meshmerize/status
ros2 topic echo /meshmerize/score
ros2 service call /meshmerize/restart std_srvs/srv/Trigger '{}'
ros2 service call /meshmerize/stop std_srvs/srv/Trigger '{}'
```

`/meshmerize/start_button` accepts a rising-edge `std_msgs/Bool`. The same START
input begins dry and actual. Services are development interfaces; standalone
firmware needs no computer. The independent referee is optional with
`referee:=false`. Its 5% path-distance tolerance is a simulator estimate, not
an official scoring decision. Penalties default to zero and can only be
supplied as `judge_penalty`; unspecified rules are not invented.

The START service requires fresh inputs and ordinary tape; it rejects a bot
left on the finish pad. `/meshmerize/status` publishes diagnostic pose in
`fused_sensor_odometry`, which integrates wheel distance and IMU heading. Graph
coordinates use a phase-relative origin and are not simulator world coordinates.
Set `session_directory` to choose the session/route output location, and
`referee_layout` when using a custom world with the independent referee.

## ESP32 build and hardware commissioning

```bash
platformio run -d src/meshmerize_firmware
# Flash only after commissioning; choose the actual serial device explicitly.
platformio run -d src/meshmerize_firmware -t upload --upload-port /dev/ttyUSB0
```

This target is **ESP32 Dev Module**, Arduino 2.0.17 via espressif32 7.0.1. It is
not an ESP32-S3 AI-CAM pin map. The example uses six ADC1 pins, a DIR/PWM driver
interface, quadrature wheel encoders and optionally an MPU6050 on GPIO16/17.
Neither encoders nor an IMU are demonstrated by the CAD snapshot. Fit and
measure them for reliable distance/loop/turn control. ROS fusion uses IMU
heading by default; firmware's `USE_IMU=true` also requires a working IMU.
Encoder-only firmware can be built with `USE_IMU=false`, with reduced pivot
accuracy. The initial gyro bias calibration requires two stationary seconds.

Before enabling motor output, edit `hardware_config.hpp`:

1. Verify every pin, motor direction, encoder sign, sensor left-to-right order
   and IMU mounting sign against the real wiring.
2. Measure **x4 quadrature ticks per output-wheel revolution**, under the actual
   gearbox. Enter `ENCODER_TICKS_PER_REV`; the default zero disables driving.
3. Verify wheel radius/separation, loaded maximum speed, driver mode, gains,
   sensor offset/height/pitch, traction, support geometry and stopping distance.
   The virtual array spans approximately 62 mm for a 30 mm line; physical
   sensor spacing must let both centre channels and an outer wing distinguish
   a branch from an offset straight line. A narrow array needs a different
   feature classifier or wider sensor placement.
4. Confirm `WHITE_HIGH`, press CAL before the match and move all six sensors
   over both black and white for ten seconds. A channel with less than 100 ADC
   counts of contrast is rejected. Motors remain stopped during calibration.
5. Set `WIRING_VERIFIED=true` only after those checks. Unconfigured or failed
   sensing keeps motor outputs zero.

ADC and GPIO voltage must stay within ESP32 limits; a 5 V analogue sensor
output requires proper level conversion. Follow the real driver/sensor supply
specifications and the event's 24 V supply ceiling. The pin table is an example,
not a verified electrical schematic. Short START release begins a phase;
holding START for two seconds requests a restart and stops the motors. After
permitted replacement, short START resumes. Radios are switched off; USB/serial
is for bench diagnostics and is not required on the arena.

## PyTorch

PyTorch can be used on the development PC for training and ROS perception. It
is not required for this six-channel PID/graph controller, and the CAD snapshot
contains no training dataset. A standard PyTorch runtime does not run directly
in this ESP32 Arduino firmware. A trained small perception model could be
quantized/exported through Espressif's ESP-DL tooling for suitable hardware,
particularly ESP32-S3/P4. That would require a real dataset, deployment work
and timing/accuracy validation. No untrained model is included or claimed to
improve navigation.

## Verification and remaining event checks

```bash
./scripts/check_controller.sh
ros2 run meshmerize_simulation verify_simulation.py --gazebo \
  --output-dir reports/controller_validation/cad_simulation_final
ros2 run meshmerize_simulation verify_mission_gazebo.py
platformio run -d src/meshmerize_firmware
```

The kinematic verifier exercises both phases on the training maze, including
handler replacement. Gazebo verification exercises actual images, IMU,
wheel odometry, dynamics, bridge and ROS controller in a separate transport
partition and DDS domain. The [validation report](../reports/controller_validation/VALIDATION.md)
records the full 282.02 s Gazebo match, final tests and firmware build.
Build output alone does not establish hardware or competition readiness.

The supplied local Techfest 2026–27 PDF is the rule baseline. Actual layouts
vary. Event eligibility still needs the real robot's dimension, supply,
mechanism, calibration, radio, code-freeze and supervised restart checks.
Physical maze trials and ambiguous dry-restart handling remain essential.
