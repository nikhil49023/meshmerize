# Meshmerize event fit assessment — 2026-10-08

The workspace is a useful ROS 2/Gazebo development foundation for Meshmerize, but the current controller is not ready to complete and score a valid competition match. Arena dimensions and basic simulator operation match the supplied rules. Maze learning, actual-run start/reset, finish confirmation, timing/restarts, LED actuation and deployment on the intended hardware remain incomplete or incorrect.

The rules baseline is the supplied [Techfest 2026–27 problem statement](../../../docs/reference/Meshemerize_Problem_Statement_compressed.pdf), read directly from the PDF. The [organizer website](https://techfest.org/competitions/meshmerize) was checked, but its fetched page exposes a JavaScript shell rather than readable rules. This assessment does not establish whether organizers have issued a newer revision. No controller, launch, model or configuration source was changed during this review. New review evidence is in this directory; the existing simulation evidence was preserved.

## Code organization and execution

| Package | Responsibility | Assessment |
|---|---|---|
| `meshmerize_core` | One ROS mission node; camera sampling, PID, turn recording/replay and scoring helpers | Runnable prototype with significant behavioral gaps |
| `meshmerize_description` | Differential-drive SDF robot, camera and passive red LED visual | Useful unmeasured draft; ideal velocity actuation |
| `meshmerize_simulation` | Metric arena JSON, world, asset generators and geometry/camera/motion verifier | Strongest completed part; one training layout |
| `meshmerize_bringup` | Gazebo/ROS bridge, mission parameters and composed launches | Builds and starts successfully |

Runtime flow is camera → `QTREmulator` → `MazeNavigator` and `LinePIDController` → `/cmd_vel`. Odometry goes to the embedded scoring helper; its heading and distances are not used to learn a navigation graph. The arena generator keeps geometry and textures consistent with one metric definition. Runtime resource lookup uses installed package locations.

## Fit against the supplied rules

| Requirement | Current fit |
|---|---|
| 2300 × 2300 mm board, orthogonal 30 mm white paths | Passes fresh geometry checks |
| 400 × 400 mm white finish square | Geometry passes; controller finish detection fails a crossing reproduction |
| Checkpoints have no painted circles; each counts once | No marks are drawn; scoring counts each once but does not restrict visits to the dry run |
| Changed competition layout; learn during dry run | No navigation coordinates are preloaded, but no graph/loop-aware learning exists |
| Actual run uses learned shortest route | Turn replay exists; distance-weighted shortest-path computation and verification are absent |
| Separate starts from START for dry and actual runs | Incorrect: automatic transition at the finish, with no waiting/start/reset interface |
| Dry 180 s, actual 150 s, shared 330 s; dry overtime reduces actual allowance | No enforcement; actual elapsed time includes dry-run time |
| At most three restarts; clock keeps running; dry checkpoint/actual START placement | No restart state or preservation/reset procedure |
| One start switch and red finish LED | Neither is implemented as an input/output; LED status is a Python Boolean |
| One-minute calibration; deposited code stays fixed | No sensor calibration workflow or stored per-channel calibration |
| Robot within 220 mm cube, onboard power, ≤24 V, permitted custom mechanism | Draft model is small; physical assembly, supply and construction cannot be certified from these files |
| Autonomous operation with nearby laptop prohibited and radios off | No deployment adapter/firmware for the ESP32 named in the project plan; runtime here is a simulator development setup |

The event does not require exactly six sensors. The eight-channel proxy is a mismatch with the project's stated SmartElex RLS-06 hardware, rather than an event violation by itself. ROS could run on suitable onboard computing; the missing item is a demonstrated untethered deployment for the chosen robot.

## Findings that block a competition claim

1. **The navigator is not a Trémaux graph solver and cannot establish a shortest route in a cyclic maze.** [maze_navigator.py:17](../../../src/meshmerize_core/meshmerize_core/maze_navigator.py#L17) stores only turn lists. [The simplifier](../../../src/meshmerize_core/meshmerize_core/maze_navigator.py#L29) removes six patterns containing `B`; it has no junction identities, visited-edge bookkeeping, heading tracking, edge lengths or loop closure. A four-left-turn cycle remains unchanged. `BRANCH_RIGHT` selects `R` even when straight is available, despite the documented left/straight/right policy. A centerline graph built independently from the training JSON has **five independent cycles**, so this limitation already matters on the current training map. Its 6.755 m shortest centerline route is an external test oracle, not knowledge available to the controller. Build a measured graph with uncertainty-aware node matching and a distance-weighted route solver; distinguish a valid learned route from a proven globally shortest route.

2. **The same finish observation can complete both runs without returning to START.** [maze_navigator.py:71](../../../src/meshmerize_core/meshmerize_core/maze_navigator.py#L71) changes directly from `DRY_RUN` to `ACTUAL_RUN`. After its two-second cooldown, another `END_ZONE` completes the match. The reproduction reports dry time 10.0 s and actual time 12.1 s after two finish events separated by 2.1 s, with no start input or relocation. `start_time` is never reset for the actual run. [meshmerize_runner.py:96](../../../src/meshmerize_core/meshmerize_core/meshmerize_runner.py#L96) waits one second inside the callback, then resumes commanding motion. Introduce stopped/waiting states and one START input for each phase; handle placement, replay index and phase timing explicitly. Preserve the match clock during restarts.

3. **A white crossing can be classified as the finish.** [qtr_emulator.py:84](../../../src/meshmerize_core/meshmerize_core/qtr_emulator.py#L84) classifies one horizontal sample row. Five all-white processing calls produce `END_ZONE`, even when only a horizontal band is white and the rest of the image is black. The same cached image is enough; five calls do not mean five new frames or sufficient forward travel. A 30 mm crossing at 0.1068 m/s can cover a sample row for about 0.28 s, longer than five 50 Hz control calls. The first observations also issue a junction turn before finish confirmation. Confirm finish size/persistence using fresh readings and controlled probing or measured travel, with separate junction and finish states.

4. **Line loss and stale input do not produce a bounded recovery or stop.** [meshmerize_runner.py:79](../../../src/meshmerize_core/meshmerize_core/meshmerize_runner.py#L79) retains the last image indefinitely and records no sensor timestamp. A cached straight image still commands 0.15 m/s after 20 seconds without an update in the reproduction. If the image is `None`, the callback simply returns and sends no stop. `OFF_LINE` falls through to PID motion, and all-black readings are treated as a dead end without distinguishing sensor loss. [The runner](../../../src/meshmerize_core/meshmerize_core/meshmerize_runner.py#L111) also accepts new junction actions during a maneuver and ignores `is_maneuvering`. Dead-end cooldown is 1.2 s while a U-turn lasts 1.53 s, allowing retriggers before completion. Add freshness checks, bounded loss recovery, maneuver gating and an explicit final stop on teardown.

5. **Steering sign and open-loop turns need correction/validation against the mounted sensor and drive model.** Synthetic image-left tape yields negative error and clockwise angular command; image-right tape yields positive error and counterclockwise command. With the current downward camera pose, this appears to steer away from the tape. This sign assessment combines reproduced commands with the model's frame orientation; a perturbed-pose Gazebo or bench tracking test should confirm the physical response before tuning. [line_pid.py:60](../../../src/meshmerize_core/meshmerize_core/line_pid.py#L60) uses fixed-duration pivots with no heading or line-reacquisition completion check. Mission nominal speeds are 0.12/0.20 m/s, while [the robot](../../../src/meshmerize_description/models/meshmerize_bot/model.sdf#L328) caps straight speed at 0.1068 m/s and angular speed at 1.94 rad/s. Pivot requests are 2.2/2.4 rad/s. Configure measured wheel limits and complete turns from feedback rather than elapsed time alone.

6. **The scoring helper cannot validate competition performance.** [meshmerize_runner.py:105](../../../src/meshmerize_core/meshmerize_core/meshmerize_runner.py#L105) always passes `shortest_path_used=True`; the helper trusts it without checking a route. Checkpoint visits are counted after dry completion and even after actual completion. The four checkpoint coordinates differ from the metric arena by approximately 73.5, 50.0, 121.2 and 127.3 mm; finish Y bounds are shifted by 100 mm. The helper's 150 mm checkpoint radius is an assumption, not a rule-defined crossing criterion. It enforces neither deadlines nor restarts. It also clamps time bonuses to zero, unlike the literal PDF formula; treatment of unsuccessful/overtime cases needs a documented interpretation. Its display says `/330.0 pts`, although its formula with four checkpoints and zero elapsed times produces 495. Separate the referee from control, use arena metadata, verify actual travel against an independent oracle and implement phase-specific clocks/checkpoints. Keep unspecified penalties configurable.

7. **Finish LED and intended hardware deployment are absent.** [The LED visual](../../../src/meshmerize_description/models/meshmerize_bot/model.sdf#L72) has zero emission and no runtime actuation. `led_status=True` does not light the simulated visual or a physical GPIO, yet can earn LED credit. The source tree has no ESP32 firmware, motor-driver adapter, physical START input, RLS-06 input adapter or radio-disable setup. The camera proxy has fixed thresholds and eight-channel-specific slices; setting its count to six alone would leave the right-wing slice empty. Implement the measured six-channel interface and onboard inputs/outputs, then verify the complete assembly and power system. The existing [master plan](../../../docs/TECHFEST_MESHMERIZE_MASTER_PLAN.md) already identifies these remaining phases accurately.

## Fresh verification and limits

| Check | Result and evidence |
|---|---|
| Package discovery and build | Exactly four packages under `src/`; all four built successfully in 2.30 s |
| Python parsing and installed controller | All source Python files parse; six core source files match installed copies |
| Geometry, SDF, sensors and straight motion | Pass; 5001 physics steps, two camera streams, 401 odometry samples and 0.2353 m westward motion. [Results](simulation/verification_results.json) |
| Combined Gazebo/bridge/controller launch | Pass as a startup/teardown check; finite 12000-step run, command bridge active, clean exits. [Log](combined_launch.log) |
| Focused behavior reproductions | Confirmed the failures above; these are bug demonstrations, not competition acceptance passes. [Results](reproduction_results.json), [script](reproduce_findings.py), [log](reproduction.log) |
| Training centerline graph | Connected, 39 nodes, 43 edges, five independent cycles. [Oracle](training_graph_oracle.json) |

The fresh checks do not demonstrate a full dry/actual match, shortest-route replay, changed-layout robustness or physical hardware readiness. EGL warnings persist, but both camera streams worked in the verification. No existing user simulator was stopped; simulator checks used separate Gazebo partitions, and the combined ROS launch used domain 86.

The next implementation order is: measure and match hardware/sensors; correct tracking, turn feedback and finish confirmation; implement one-button phase/timer/restart behavior; add graph exploration and shortest-route replay; then validate with an independent referee on unseen cyclic layouts and untethered hardware. Preserve the successful arena/package work.

To rerun the saved behavior reproductions from the workspace root:

```bash
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
python3 reports/event_readiness/2026-10-08/reproduce_findings.py
```

## PyTorch feasibility

PyTorch can be used in the ROS/Gazebo development environment. A fresh import and tensor operation succeeded using the ROS Python `/usr/bin/python3` (3.12.3), with PyTorch `2.11.0+cu130`. CUDA was reported available and the detected GPU was an NVIDIA GeForce RTX 3050 Laptop GPU. The current source does not yet use PyTorch.

For the project's ESP32/ESP32-S3 target, train a small model on the PC and deploy a converted, quantized model through a microcontroller inference runtime. Espressif provides PyTorch-to-`.espdl` export through ESP-PPQ and inference through ESP-DL. ESP32-S3 has acceleration; the original ESP32 uses slower C operators. Validate operator support, RAM, flash and inference latency for the exact board/model. [Espressif's deployment guide](https://docs.espressif.com/projects/esp-dl/en/latest/getting_started/readme.html)

The supplied event rules do not prohibit machine learning. The deployed system must still run autonomously onboard, keep radios off and comply with the code-deposit rule. PC training belongs before competition operation. A possible ML addition is junction/finish classification from sensor history or camera input. The immediate recommendation is to establish calibrated PID tracking and graph-based route planning first; PyTorch does not by itself repair the demonstrated phase, timing or scoring errors.
