# Controller validation — 8 October 2026

The replacement controller completed dry exploration and actual replay in
Gazebo using the supplied CAD bot. The ESP32 target compiled successfully.
These results establish a working simulation and buildable firmware; physical
competition readiness still depends on hardware commissioning and maze trials.

## Final evidence

| Check | Result | Evidence |
|---|---|---|
| ROS workspace build | Six packages built successfully | [Build log](final_workspace_build.log) |
| Shared controller | 44 C++ assertions passed, including graph loops, replay, phase clocks, restarts, stale input and snapshot validation | [Final tests](tests_final.log) |
| ROS adapter and perception | Nine Python tests passed with real ROS message types | [Final tests](tests_final.log) |
| Independent arena oracle | Geometry/path test passed under Jazzy's Python 3.12 | [Final tests](tests_final.log) |
| Colcon result collection | 12 reported test results; zero errors, failures or skips | [Result summary](test_results_summary.log) |
| Full training maze, ideal kinematics | Dry 176.70 s; actual 94.86 s; match 273.56 s; 28 nodes; stopped with LED on | [Kinematic result](kinematic_final/kinematic_results.json), [trace](kinematic_final/kinematic_trace.csv) |
| Full training maze, Gazebo dynamics | Dry 181.72 s; actual 99.14 s; match 282.02 s; 28 nodes; no controller fault | [Mission result](gazebo_full_mission_final/mission_results.json), [sensor/status trace](gazebo_full_mission_final/mission_trace.json) |
| Latest Gazebo integration and shutdown | Two phases completed on the straight fixture; finish position, LED topic, referee and clean process exit verified | [Smoke result](gazebo_smoke_shutdown/mission_results.json), [launch log](gazebo_smoke_shutdown/launch.log) |
| CAD, arena and rendering | 2300 mm square board, 30 mm tape, 400 mm square finish; stable forward motion; live 160 × 120 sensor images | [Geometry/dynamics result](cad_simulation_final/verification_results.json), [overview](cad_simulation_final/gazebo_fixed_world.png) |
| ESP32 compilation | 68,308 bytes RAM (20.8%); 918,825 bytes flash (70.1%) | [Firmware build](firmware_final_build.log) |

![Full Gazebo mission: motion transition positions and match timing](match_validation.png)

The plot connects sampled motion-transition positions, rather than a continuous
ground-truth recording. An [SVG version](match_validation.svg) is also available.

## What the simulation establishes

The full Gazebo run used actual rendered images, wheel odometry, IMU messages,
the ROS bridge and CAD wheel/contact dynamics. The bot learned its own local
graph; it received neither arena coordinates nor simulator ground-truth pose.
An external verification fixture replaced the stopped bot at START between
phases and sent the second START, representing the handler's action.

At completion, commands were zero, the red LED was on and the simulator's
independent position was inside the finish pad. The run used 282.02 s of the
330 s match budget. Its 1.72 s dry overrun consumed part of the actual allowance;
the actual phase still completed within the remaining time.

The measured learned route was 6.854 m in Gazebo. The independent geometric
oracle is 6.755 m to the finish entry. Those lengths use different measurements
and finish observations. Unexplored branches remain, so the controller correctly
reports `shortest_certified=false`. Full-maze completion does **not** establish
global shortest-path scoring credit.

The latest straight-fixture run independently measured 0.600008 m against a
0.600 m oracle, confirmed its shortest-path estimate and collected the referee
output. It also verified clean mission, referee, bridge and Gazebo shutdown
after fixing signal handling. The full-maze run preceded that shutdown fix and
did not collect a final independent score. The straight fixture provides a
focused integration check, not another full-maze or official event score.

## Physical and event limits

- The original STEP envelope is 183.40 × 174.40 × 74.40 mm. The simulated LED
  also fits within 220 mm. Real assembled dimensions must be measured.
- Motor RPM, mass distribution, support geometry, traction and sensor placement
  are provisional. The camera is a six-channel reflectance proxy, not a sensor
  demonstrated by the CAD snapshot.
- ESP32 firmware is compiled but has not been flashed or tested on the robot.
  `WIRING_VERIFIED=false` and zero encoder resolution deliberately keep motors
  disabled until the real wiring and measurements are entered. The default
  target needs six analogue sensors, wheel encoders and an MPU6050.
- Dry checkpoint restart resumes only from a unique learned exit signature and
  orientation. Repeated or symmetric signatures remain stopped. General dry
  checkpoint relocalization is not established; this is a material competition
  limitation. Normal phase replacement and actual START replay were exercised.
- Physical calibration, battery/driver checks, radio shutdown, code freeze and
  supervised trials on varied layouts remain required. The local event PDF is
  the rules baseline; the training world reconstructs its drawing.

See the [controller and firmware guide](../../docs/CONTROLLER_AND_FIRMWARE.md)
for the logic, wiring example and commissioning sequence, and the preserved
[event assessment](../event_readiness/2026-10-08/ASSESSMENT.md) for the rule review.

## Reproduce

From `/mnt/faststorage/MAZE`:

```bash
./scripts/build_workspace.sh
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
./scripts/check_controller.sh
ros2 run meshmerize_simulation verify_simulation.py --gazebo \
  --output-dir reports/controller_validation/cad_simulation_final
ros2 run meshmerize_simulation verify_mission_gazebo.py
platformio run -d src/meshmerize_firmware
```

The Gazebo tools isolate their transport partition and DDS domain and clean up
their own processes. Earlier directories in this report folder preserve failed
development experiments; the table above identifies the final evidence.
