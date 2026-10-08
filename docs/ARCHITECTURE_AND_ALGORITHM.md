# Architecture and navigation algorithm

This document describes the implementation inspected on 8 October 2026. The
project has a shared navigation controller, a ROS/Gazebo adapter and a standalone
ESP32 adapter. A simulation completion is evidence about that particular model,
configuration and run; it does not establish physical or competition readiness.

The latest recorded GUI match completed dry exploration in **176.738 s**, then
stopped **32.018 s into actual replay with `REPLAY_MISMATCH`**. The next expected
node was 10. Observed and expected ports both equalled 11, but measured arrival
distance was 0.5540 m against an expected 0.2362 m, so the distance check failed.
The earlier turn-only contact run passed at 177.119 s dry / 96.138 s actual.
These different outcomes leave replay reliability unresolved; the failed actual
run is not a faster completion. See the [latest GUI result](../reports/matches/20261008-210919-307877/mission_results.json),
[its summary](../reports/matches/20261008-210919-307877/SUMMARY.md) and
[earlier passing run](../reports/tonight/gazebo-turn-only-final/SUMMARY.md).

The simulation still uses **49.79 mm diameter reference-CAD wheels**. The team's
physical wheels are reported as **67 mm diameter × 20 mm tread width**, with
motors labelled 60 RPM. Encoders are now reported available, but their wiring,
voltage, signs, counts per wheel revolution and rolling accuracy remain
uncommissioned. Neither those physical wheels nor measured motor/battery
performance have been calibrated into the current simulation or mission firmware.

## Package and source boundaries

| Package | Responsibility | Main sources |
|---|---|---|
| `meshmerize_controller` | Portable C++17 navigation, calibrated reflectance processing, graph and route snapshots; native library for Python | [controller.hpp](../src/meshmerize_controller/include/meshmerize_controller/controller.hpp), [controller_api.cpp](../src/meshmerize_controller/src/controller_api.cpp) |
| `meshmerize_core` | ROS node, camera-to-six-sensor proxy, wheel/IMU odometry adapter, Python native binding | [meshmerize_runner.py](../src/meshmerize_core/meshmerize_core/meshmerize_runner.py), [qtr_emulator.py](../src/meshmerize_core/meshmerize_core/qtr_emulator.py), [odometry.py](../src/meshmerize_core/meshmerize_core/odometry.py), [native_controller.py](../src/meshmerize_core/meshmerize_core/native_controller.py) |
| `meshmerize_firmware` | Standalone ESP32 mission adapter and separate bounded L298 bench program | [main.cpp](../src/meshmerize_firmware/src/main.cpp), [hardware_config.hpp](../src/meshmerize_firmware/include/hardware_config.hpp), [bench_main.cpp](../src/meshmerize_firmware/src/bench_main.cpp) |
| `meshmerize_description` | Reference robot geometry, physics and sensor model; separate adjustable chassis study | [model.sdf](../src/meshmerize_description/models/meshmerize_bot/model.sdf), [prototype.scad](../src/meshmerize_description/models/hardware_prototype/prototype.scad) |
| `meshmerize_simulation` | Arena/world, independent referee, match recorder and development fixtures | [world](../src/meshmerize_simulation/worlds/meshmerize_world.sdf), [referee](../src/meshmerize_simulation/scripts/competition_referee.py), [match harness](../src/meshmerize_simulation/scripts/verify_mission_gazebo.py) |
| `meshmerize_bringup` | Launch composition and runtime parameters/topic mappings | [launch files](../src/meshmerize_bringup/launch/), [configurations](../src/meshmerize_bringup/config/) |

All ROS packages live under `src/`. Runtime resources and the native library are
installed by their owning packages and found through the ament index. Python
helpers are ordinary modules, not additional ROS nodes. The registered mission
executable is `ros2 run meshmerize_core meshmerize_runner`.

## One controller, two adapters

The `Controller` consumes time, a pose estimate and a sensor observation. It
returns desired forward velocity `v` and yaw rate `w`. Its inputs contain no arena
layout, oracle route, checkpoint coordinates or ground-truth pose. Its graph is
built from observations during the dry run.

```mermaid
flowchart LR
    subgraph Simulation
        GZ[Gazebo robot: camera, IMU, wheel odometry]
        BR[meshmerize_bridge]
        ROS[meshmerize_mission_runner]
        NATIVE[Python ctypes / C ABI]
        GZ --> BR --> ROS --> NATIVE
        NATIVE --> C[Shared C++ Controller]
        C --> ROS
        ROS -->|cmd_vel and LED| BR
        BR --> GZ
    end
    subgraph Physical_robot
        INPUT[Six ADC inputs, encoders, gyro, buttons]
        ESP[Standalone ESP32 adapter]
        OUTPUT[Motor PWM/direction and red LED]
        INPUT --> ESP --> C
        C --> ESP --> OUTPUT
    end
```

Desktop code compiles the shared header into `libmeshmerize_control.so`.
`NativeController` owns a C ABI handle, sets ctypes argument/result types and
closes the allocation on cleanup. `maze_create` retains its original twelve-value
configuration interface; `maze_configure_motion` separately sets probe ratio,
turn gain/rate and braking pause while the controller is `READY_DRY`.

The ESP32 includes the same header directly. It does not require a ROS agent,
laptop or wireless navigation link. Sharing the algorithm does **not** mean both
adapters have identical perception, physics or configuration values. In
particular, the current ROS candidate uses turn gain 4; the current ESP32
`configuration()` only replaces wheel speed and track from hardware constants,
leaving other `Config` defaults, including turn gain 3, in effect.

## ROS nodes, topics and services

`meshmerize.launch.py` includes `simulation.launch.py` and `autonomy.launch.py`.
The former starts `gz sim` with installed model/plugin resource paths. The latter
launches the ROS bridge, mission node and optional referee. The match harness is
an additional observer/orchestrator when a verification script is used.

| Node/process | Role |
|---|---|
| Gazebo `DiffDrive` system | Applies `/cmd_vel`, publishes wheel-derived `/odom` |
| Gazebo camera and IMU systems | Publish camera images and IMU measurements |
| Gazebo `OdometryPublisher` | Publishes independent model pose for measurement |
| `/meshmerize_bridge` | Explicit one-way mappings between Gazebo and ROS transport |
| `/meshmerize_mission_runner` | Fresh-input checks, perception, shared controller, commands, status and session saving |
| `/meshmerize_referee` | Independent simulation checkpoint/finish/trajectory scoring estimate |
| `/meshmerize_match_harness` | Starts phases, simulates handler replacement, records measurements and checks completion |

The mappings are defined in [bridge.yaml](../src/meshmerize_bringup/config/bridge.yaml).

| Topic | ROS type | Producer → consumer |
|---|---|---|
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo → ROS nodes using simulation time |
| `/meshmerize_bot/downward_camera` | `sensor_msgs/msg/Image` | Gazebo camera → mission perception; optional harness image recording |
| `/odom` | `nav_msgs/msg/Odometry` | Gazebo wheel odometry → mission odometry adapter |
| `/imu/data` | `sensor_msgs/msg/Imu` | Gazebo IMU → mission odometry adapter |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Mission → Gazebo drive; observed by harness |
| `/meshmerize/reflectance` | `std_msgs/msg/Float32MultiArray` | Mission → six normalized camera-proxy readings for logs |
| `/meshmerize/status` | `std_msgs/msg/String` | Mission → JSON telemetry, referee and harness |
| `/meshmerize/finish_led` | `std_msgs/msg/Bool` | Mission → Gazebo LED plugin, referee and harness |
| `/model/meshmerize_bot/odometry` | `nav_msgs/msg/Odometry` | Gazebo model ground truth → referee and harness only |
| `/meshmerize/score` | `std_msgs/msg/String` | Referee → independent score-estimate JSON |
| `/meshmerize/start_button` | `std_msgs/msg/Bool` | Optional ROS button input → mission; rising edge requests START |

The mission exposes three `std_srvs/srv/Trigger` services:

- `/meshmerize/start`: requires fresh configured inputs and ordinary line under
  the sensors, then starts dry or actual according to the controller phase. A dry
  restart first attempts autonomous signature relocalization.
- `/meshmerize/restart`: stops and requests the bounded restart workflow.
- `/meshmerize/stop`: publishes zero velocity and stops a running controller.

Sensor subscriptions use best-effort QoS with depth 1. Status and LED publishers
use transient-local depth 1 so a late observer can obtain the current state.
The default control timer is 50 Hz; JSON status is published approximately every
0.20 simulation seconds. Each received image is processed by the controller
once. Timer ticks continue updating deadlines between images.

Input freshness is based on host monotonic receipt time, with a default 0.5 s
camera/odometry/configured-IMU timeout. A separate 10 Hz steady-clock watchdog
publishes zero even if simulation time pauses. Invalid frames stop commands;
stale inputs fault a running mission. Shutdown publishes zero before destroying
the controller and ROS context. `simulation_autostart` is disabled by default.

### Navigation inputs and independent measurements

With `use_imu=true`, `FusedOdometry` projects incremental wheel displacement into
the robot frame and rotates it using the measured IMU heading increment. It does
not use the independent model-position topic. Invalid IMU orientation or stale
configured inputs prevent motion. With `use_imu=false`, the ROS node uses wheel
pose/yaw directly; this is a configuration option, not proof of physical heading
accuracy.

The referee knows the test layout; the navigator does not. The harness uses
ground truth to check START/finish placement and to simulate physically replacing
the robot at START while it is stopped in `WAIT_ACTUAL`. It calls Gazebo's
`set_pose` service, waits for settling and requests the second START. This is
handler simulation, not navigation or a hardware-reset simulation. Replacement
time remains part of the overall match clock.

## Six-sensor observation processing

Both adapters produce a normalized lateral error and the following bit mask:

| Bit | Flag | Meaning |
|---:|---|---|
| 1 | `LINE` | Sufficient white-line evidence |
| 2 | `LEFT` | Left outer sensor plus both centre sensors active |
| 4 | `RIGHT` | Right outer sensor plus both centre sensors active |
| 8 | `STRAIGHT` | At least one centre sensor active with line evidence |
| 16 | `WIDE` | Broad white region / finish candidate |

Positive error means tape is to the robot's **left**. For six normalized readings
`r[i]`, the weighted error is `sum(r[i] * (1 - 2*i/5)) / sum(r[i])`.
Line evidence requires total reading above 0.4 and either contrast above 0.25 or
all readings above 0.65. Branch thresholds are 0.60.

The ROS `QTREmulator` samples six small patches across a configurable span on the
downward image's centre row. Grayscale values are normalized using black/white
camera calibration. Its `WIDE` flag additionally requires over 90% of a central
image region to be white and every sample above 0.65. This area check reduces
confusion between a junction and a finish pad in the rendered image.

The ESP32 `Reflectance` class instead normalizes each ADC channel independently:
`clamp((raw - black) / (white - black), 0, 1)`. Calibration accepts either output
polarity and requires at least 100 ADC counts of black/white separation per
channel. Physical `WIDE` uses all six readings above 0.65; it has no camera-area
test. A broad junction can therefore initially resemble a finish candidate.
Distance confirmation in the controller must disambiguate it, and this still
needs physical validation. The firmware averages four ADC reads per channel.

## Dry exploration and learned graph

START establishes a local frame at the robot's current pose. The initial forward
heading is local direction 0. Four cardinal directions correspond to local
`+x`, `+y`, `-x`, `-y`; relative sensor branches are rotated into this frame.
The implementation assumes an orthogonal line network. Arbitrary curved or
non-right-angle mazes need separate validation or algorithm changes.

Each of up to 128 graph nodes stores its observed position, exit-port mask, four
neighbours, measured edge lengths and traversal counts. `Graph.observe` matches
positions within the node tolerance (default 35 mm). Multiple possible matches
are rejected as ambiguous. Port observations are accumulated by bitwise OR.
`connect` creates reciprocal cardinal links, rejects conflicting links and uses
the **first Euclidean landmark-to-landmark measurement** as the edge weight;
later traversals validate topology without replacing that weight.

At a node, dry mode selects an unknown exit in this order: **left, straight,
right, back**. If none is unknown locally, it finds the nearest reachable node
with an unresolved exit using shortest distance through the learned graph.
This supports revisiting frontiers and loop closure rather than indefinite
wall following. If no usable direction is found, it faults.

The mission does not contain a checkpoint-priority policy or a preloaded arena
map. Checkpoint observations and credit currently belong to the independent
simulation referee.

### Junction landmarks and motion states

`TRACK` follows the line with PID yaw correction. Integral error is bounded and
the derivative is filtered. Forward speed is reduced as steering effort grows.
The two wheel commands are saturated together, preserving requested curvature:
`left = v - w*track/2`, `right = v + w*track/2`.

A successor junction becomes armed only after ordinary line is observed with
absolute error below 0.20 and heading error below the configured tolerance.
This protects against treating the old junction, swept by the sensor array during
a turn, as a new one.

`PROBE` collects left/right evidence while moving the axle toward a landmark.
Normal probe travel is `sensor_offset + line_width/2`, at the configured probe
ratio (default 0.65) of phase speed. A dead-end probe uses the conservative
distance `max(0, sensor_offset - track/2 - line_width)` to preserve pivot space.
The incoming port is always included; observed branches and line remaining at
the probe endpoint determine the other ports. Probing has a bounded travel-time
deadline and heading correction. Its travel cannot simply be removed from run
time: the forward sensors detect a junction before the axle reaches it.

`TURN` first commands zero for the fixed braking interval (default 0.30 s), then
applies heading feedback capped at the turn rate (default 1.5 rad/s). The shared
heading tolerance is 0.055 rad, with a 5 s turn/reacquisition deadline. After
heading alignment, `REACQUIRE` requires ordinary line evidence; otherwise it
performs a bounded low-rate search.

`CLEAR` leaves the node, using 75% phase speed on line or 50% with heading
correction. A known long edge suppresses an immediate old-junction recross while
clearing. Short edges retain immediate branch detection. A special learned
short-edge path can arrive from the stored neighbour position and odometry when
the forward array has already passed the next junction; this is not an
independent fresh port observation.

A brief line loss first reduces speed. Depending on error and travel, it then
initiates a dead-end probe or `RECOVER`, which searches toward the last error.
Recovery is bounded by the default 1 s loss timeout. Sensor geometry, short edges,
old-junction recrosses and lighting are therefore important regression cases.

## Finish and shortest-route limitations

While probing, a continuously broad white observation must extend for the
configured finish-confirmation distance (default 75 mm), and the axle must also
advance beyond `sensor_offset + line_width/2` from the probe anchor. Repeated
stationary observations cannot satisfy distance confirmation.

At dry finish the controller records a terminal node, runs distance-weighted
Dijkstra from node 0, stores the resulting route, sets the red finish LED and
enters `WAIT_ACTUAL`. It stops exploration at that point. Dijkstra minimizes
learned edge distance; it does not minimize turn count or expected traversal time.

`shortest_certified` is true only when the learned graph has no observed port
without a neighbour. It is a claim about learned coverage, not proof that the
robot detected every physical branch correctly. A route can be shortest in the
learned graph while an unexplored loop offers a shorter event route. Earlier
sample analysis retained eight unresolved ports, so the global certificate was
false even though an offline oracle-vertex audit found the nominal shortest
sample topology.

The referee separately compares the driven actual trajectory with an oracle. Its
5% distance tolerance and the offline audit's 40 mm vertex radius are provisional
development metrics, not supplied official judging thresholds. Controller finish,
first physical pad entry and oracle route endpoints also differ. See the
[sample audit](../reports/tonight/turn-only-analysis/BASELINE.md).

## Actual replay validation

A second START at the physical START position enters `ACTUAL`, establishes a new
pose origin and resets route progress. The graph is preserved. Current replay
still probes junctions; it has no general moving-validation fast path.

At a normal observed arrival, actual mode requires all of:

1. The learned outgoing neighbour equals the next route node.
2. The observed port mask exactly equals that node's learned mask.
3. Arrival displacement from the preceding landmark differs from learned edge
   length by no more than `node_tolerance + 0.10 * learned_length`.

Failure stops replay with `REPLAY_MISMATCH`. Successful matching corrects the
translational odometry origin at that learned landmark; IMU heading is unchanged.
Replay then chooses the learned route's next direction. The short-edge exception
described above uses learned ports and therefore has weaker fresh-observation
evidence than a full probe.

Telemetry's `replay_validation` reports expected node, observed/expected ports,
observed/expected distances and `failed_checks`: bit 1 topology, bit 2 ports,
bit 4 distance. The latest GUI failure had bit 4 set. This diagnosis identifies
the rejected check; it does not by itself prove whether the upstream cause was a
missed junction, sensor arming, landmark drift or another timing/physics effect.
Validation should remain intact while that failure is investigated.

At actual finish, the controller also requires route progress to correspond to
the learned terminal node. It then records actual time, lights the LED and enters
`COMPLETED`. Both adapters send zero motion outside running phases.

## Phases, clocks and restarts

```mermaid
stateDiagram-v2
    [*] --> READY_DRY
    READY_DRY --> DRY_RUN: START with valid inputs
    DRY_RUN --> WAIT_ACTUAL: confirmed finish and learned route
    WAIT_ACTUAL --> ACTUAL_RUN: replaced at START, then START
    ACTUAL_RUN --> COMPLETED: confirmed terminal replay finish
    DRY_RUN --> FAULT: invalid input, loss or mapping failure
    ACTUAL_RUN --> FAULT: invalid input, loss or replay failure
    DRY_RUN --> RESTART_WAIT: restart request
    ACTUAL_RUN --> RESTART_WAIT: restart request
    FAULT --> RESTART_WAIT: eligible restart request
    RESTART_WAIT --> DRY_RUN: unique observed signature relocalization
    RESTART_WAIT --> ACTUAL_RUN: START at original START
```

The controller permits at most three restarts. Dry restart searches all learned
nodes and cardinal orientations for exactly one match to the observed exit
signature. It does not accept an operator-supplied checkpoint ID or coordinates.
Ambiguous signatures leave the robot stopped with relocalization required, so
arbitrary checkpoint placement cannot be assumed resumable.

Actual restart begins route replay again from START. Dry/actual phase clocks and
the overall match clock continue through eligible fault/restart waiting; a
restart does not grant a fresh time budget. Waiting between dry and actual is
included in the overall clock. Completed elapsed time is frozen for later logs.

The shared implementation enforces **330 s overall** and **150 s actual** by
entering `TIMEOUT`. It currently has **no separate 180 s dry hard timeout**.
The supplied dry allowance and scoring formula should therefore not be described
as an implemented 180 s stop. The referee implements the literal dry-time score
term, including negative overtime. Its score remains an estimate rather than an
official compliance determination.

## Persistence and power loss

Snapshots contain graph, route and finish node with magic `0x4d5a3032`, version 2,
record size and CRC32. Restore checks graph reciprocity, finite coordinates and
positive lengths, route endpoints/connectivity, and shortest distance within the
stored graph. The structure is compiler/target-local; it is not a portable wire
format between desktop and ESP32. Configurations and running match clocks are
not serialized into it.

The ROS adapter atomically replaces `session.json` on phase changes. It also
writes `route.bin` at `WAIT_ACTUAL` and `COMPLETED`. Session JSON explicitly records
`clock_resume_supported: false`. The running node does not automatically import
a saved map. The C ABI's restore facility exists for explicit testing/rehearsal;
it enters `WAIT_ACTUAL` and does not resurrect a competition clock.

ESP32 stores calibration and an inspection route in the `meshmerize` Preferences
namespace. Calibration has its own magic/CRC and can load at boot. A saved route
is not automatically restored after reset. The usable dry-to-actual route remains
in RAM; route-save failure is reported without discarding it. Power cycling
cannot be used as a timed-match resume mechanism.

## ESP32 adaptation and present commissioning gaps

The mission loop runs nominally every 20 ms. Both edges of both encoder signals
are counted for x4 quadrature; invalid two-bit transitions contribute zero.
Measured counts per wheel revolution and wheel radius convert increments into
distance. Heading is wheel differential by default calculation, replaced by
integrated gyro Z when `USE_IMU` is enabled. The current gyro adapter expects an
MPU-style register interface, configures 500 degrees/s scaling and estimates
stationary bias over roughly two seconds. It is not a general IMU driver.

Wheel speed control uses target-speed feedforward plus per-wheel PI and
conditional integration at PWM saturation. PWM is 20 kHz / 10 bit. A delayed
control step over 100 ms or failed required gyro read stops/faults motion. The
adapter disables Wi-Fi and Bluetooth and configures a task watchdog.

START is blocked until wiring is marked verified, encoder counts are positive,
reflectance calibration is valid and the configured IMU is ready. The current
configuration still has `WIRING_VERIFIED=false`, `ENCODER_TICKS_PER_REV=0` and CAD
wheel geometry. A short START-button release starts a phase; a two-second hold
requests restart. Pre-run calibration samples a manual black/white sweep for ten
seconds while motors remain stopped.

The current mission motor interface is **one DIR plus one PWM per motor**. A raw
L298 ZX-040 needs **EN plus two IN signals per motor**, which the separate bench
program implements. The mission interface must be adapted and its pins checked
against encoders before using that board for autonomous navigation. The bench
pin allocation is different; copying it into the mission without checking
conflicts is insufficient.

`bench_esp32dev` is a separate PlatformIO build target for bounded motor bursts
and ADC logging. It does not run the maze controller or commission odometry.
The mission target is `esp32dev`. See [platformio.ini](../src/meshmerize_firmware/platformio.ini)
and the [bench/prototype guide](BENCH_TEST_AND_PROTOTYPE.md) for the actual
measurement workflow and verification gates.

## Configuration, testing and planned improvements

ROS motion defaults come from [native_controller.py](../src/meshmerize_core/meshmerize_core/native_controller.py)
and are supplied through [mission.yaml](../src/meshmerize_bringup/config/mission.yaml).
The experimental [tonight_candidate.yaml](../src/meshmerize_bringup/config/tonight_candidate.yaml)
keeps nominal speeds 0.110/0.125 m/s, wheel cap 0.15642 m/s, probe ratio 0.65,
turn cap 1.5 rad/s and 0.30 s braking pause, changing turn gain to 4. Config values
must be finite and obey the shared bounds. Parameters are read at node startup;
the adapter has no live controller-retuning callback.

Firmware configuration is compile-time and independent of ROS YAML. Wheel radius
affects its odometry conversion; track and wheel speed are passed to `Config`.
Sensor offset, pitch/height, effective wheel radius, loaded RPM, braking,
motor asymmetry, battery sag and driver losses need measurements rather than
nominal labels. Updating a YAML file alone does not update the SDF physics model
or physical firmware.

Existing checks cover controller contracts, perception, odometry, ROS adapter
stopping, scoring/log analysis and bench policy/serial capture. Planar fixtures
support seeded sensor/motor-response stresses; Gazebo adds rendered sensing and
contact dynamics. The harness records input hashes, topic rates/gaps, JSONL/CSV,
MCAP and completion checks. It does not emulate ESP32 electronics, ADC
quantization, a physical L298 circuit or measured battery sag.

The following are **planned, not implemented guarantees**:

- Calibrated physical geometry/power/motor profiles and a raw-L298 mission backend.
- Moving validation through known junctions while preserving observed topology
  and landmark-distance checks.
- Feedback-based settling instead of a fixed braking pause, and measured
  acceleration/braking lookahead on learned straights.
- Broader altered-maze coverage and better dry exploration/shortest-route assurance.

Faster probe ratio 0.82 was rejected after replay failures; it should not be
promoted by removing mismatch checks. With only 60 RPM motors, commissioning and
tested parameter changes take priority over a large rewrite before the zonal.
See the [performance plan](PERFORMANCE_IMPROVEMENT_PLAN.md) and
[implementation evidence](../reports/tonight/IMPLEMENTATION.md) for proposed work
and its current limits. The latest failed GUI replay remains a required
regression before claiming repeatable end-to-end operation.
