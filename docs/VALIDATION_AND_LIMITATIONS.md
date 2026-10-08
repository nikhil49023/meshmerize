# Validation evidence and practical limits

This document records the evidence available on 8 October 2026. The project has
host tests, compiled ESP32 targets and recorded ROS/Gazebo matches. It has **no
measured physical robot performance**. The latest recorded GUI match failed
actual replay, so an earlier completed match cannot establish repeatable contact
operation or competition readiness.

Use [the end-to-end simulation guide](END_TO_END_SIMULATION.md) for node/topic
details, [the bench guide](BENCH_TEST_AND_PROTOTYPE.md) for electrical work and
[the performance plan](PERFORMANCE_IMPROVEMENT_PLAN.md) for the work order.
[The implementation report](../reports/tonight/IMPLEMENTATION.md) indexes the
recorded preparation work.

## What each validation level establishes

| Level | Evidence | What it checks | What remains outside its scope |
|---|---|---|---|
| Host contracts | C++ controller/bench-policy checks and Python suites | State transitions, bounds, selected junction/replay cases, adapters, recording, scoring arithmetic and serial-host behavior | Actual GPIO, ADC readings, motor response, physical navigation |
| ESP32 compilation | Both PlatformIO environments compile | Code builds for the selected ESP32/Arduino toolchain | Upload, wiring correctness, real execution timing or motor operation |
| Planar controller fixture | Four variants, five explicit scenarios each | Shared controller driven by six virtual reflectance footprints and ideal pose inputs; optional noise and wheel-response assumptions | Gazebo contact, tyre slip, rendering, measured odometry errors or electronics |
| ROS/Gazebo contact match | Recorded dry, replacement and actual phases | Installed ROS adapter, rendered sensor proxy, wheel odometry/IMU, command limits, physical contacts and independent finish observations | Calibrated 67 mm wheels, motor curves, battery sag, ADC quantization, ESP32 timing or a real L298 circuit |
| Physical rolling tests | Pending | Real power, sensing, feedback, chassis and repeated maze operation | Event ranking until tested on the event arena |

The fixture and referee own the arena geometry and independent oracle. The
navigator receives reflectance and pose/feedback inputs; the oracle is a test
instrument, not an arena map provided to the robot. See
[the planar fixture](../src/meshmerize_simulation/scripts/verify_controller.py),
[the contact harness](../src/meshmerize_simulation/scripts/verify_mission_gazebo.py)
and [the referee](../src/meshmerize_simulation/scripts/competition_referee.py).

## Recorded host/build checks

[The colcon summary](../reports/tonight/test_results.log) reports **24 test
results, zero errors, zero failures and zero skips**. This is the test framework's
result count, not 24 independent robot behaviors: pytest cases and their CTest
wrappers contribute to the aggregate. [The detailed log](../reports/tonight/tests.log)
records 54 controller checks, 14 bench-policy checks and 18 Python cases:

| Suite | Recorded checks/cases |
|---|---:|
| Shared C++ controller | 54 checks |
| C++ bench policy | 14 checks |
| Core odometry, perception and ROS adapter | 9 Python cases |
| Arena oracle | 1 Python case |
| Match recording | 3 Python cases |
| Scoring/timing analysis | 2 Python cases |
| Bench serial capture | 3 Python cases |

These counts must not be summed with the 24 framework results as additional
independent coverage. The tests cover the implemented contracts and selected
regressions; they do not prove correctness on every maze.

[The workspace build log](../reports/tonight/workspace_build.log) records six ROS
packages building. [The firmware log](../reports/tonight/firmware_build.log)
records successful compilation of `esp32dev` and `bench_esp32dev` using
`espressif32@7.0.1`. Neither target was uploaded during this preparation work.
[Height-gauge mesh validation](../reports/tonight/print_trials/validation.json)
checks dimensions, volume, winding and watertightness. OpenSCAD rendering of the
adjustable base and final fitted mounts remains pending; mesh checks on the
gauges do not establish that the chassis fits actual components.

## Controlled planar experiments

[The final experiment summary](../reports/tonight/experiments-release/EXPERIMENTS.md)
and [machine-readable results](../reports/tonight/experiments-release/benchmark.json)
retain parameters, scenarios and input/library hashes.

| Variant | Completed | Median actual among completed runs | Worst completed actual |
|---|---:|---:|---:|
| Default | 5/5 | 98.420 s | 98.500 s |
| Faster probe, ratio 0.82 | 3/5 | 93.280 s | 93.700 s |
| Turn gain 4.0 | 5/5 | 95.780 s | 95.860 s |
| Faster probe and turn gain 4.0 | 3/5 | 90.360 s | 91.560 s |

This is **one training topology with five scenarios per variant**, not twenty
different mazes. The nonideal scenarios use unmeasured assumptions: reflectance
noise, small per-wheel gain differences, 40–60 ms motor response and a 0.5 m/s²
wheel-acceleration limit. The planar fixture has no slip or image rendering and
provides ideal pose feedback. Failed runs are excluded from median/worst timing
statistics; their shorter elapsed times are not completed-match improvements.

The faster-probe profiles were rejected. The experimental
[turn-only profile](../src/meshmerize_bringup/config/tonight_candidate.yaml)
keeps probe ratio 0.65, the default nominal speeds, wheel cap and 300 ms brake
pause; its changed turn gain is 4.0. A passing planar result alone does not
justify promoting it to hardware or competition use.

## Contact-match results, including failures

| Recorded run | Dry | Actual | Result |
|---|---:|---:|---|
| [Final default profile](../reports/tonight/gazebo-baseline-final/SUMMARY.md) | 181.879 s | 98.878 s | Completed; all 14 harness checks passed |
| [Final turn-only profile](../reports/tonight/gazebo-turn-only-final/SUMMARY.md) | 177.119 s | 96.138 s | Completed; all 14 harness checks passed |
| [Later GUI turn-only run](../reports/matches/20261008-210919-307877/SUMMARY.md) | 176.738 s | Fault at 32.018 s | `REPLAY_MISMATCH`; actual did not finish |
| [Early faster-probe candidate 01](../reports/tonight/gazebo-candidate-01/SUMMARY.md) | 169.219 s | Fault at 31.800 s | `REPLAY_MISMATCH` |
| [Early candidate 02](../reports/tonight/gazebo-candidate-02/SUMMARY.md) | Fault at 71.479 s | Not started | `TURN_TIMEOUT` |
| [Early candidate 03](../reports/tonight/gazebo-candidate-03/SUMMARY.md) | 169.358 s | Fault at 15.619 s | `REPLAY_MISMATCH` |

The final default/turn-only total match times are respectively **281.899 s** and
**274.419 s**, including replacement/start time. Their difference is 4.760 s dry
and 2.740 s actual, or 7.480 s overall. This is one successful contact comparison
per final profile, not a measured reliability distribution.

The later GUI failure is material: the
[recorded diagnostics](../reports/matches/20261008-210919-307877/mission_results.json)
expected node 10 with ports 11 and an edge distance of 0.236239 m. Observed ports
were also 11, but observed distance was 0.554032 m. `failed_checks=4` identifies
the distance check. The strict replay check stopped the run; both an investigation
of the landmark/edge observation and repeatable retesting are required. Matching
ports do not justify ignoring the distance mismatch.

The 14 checks comprise dry START acceptance/finish, handler replacement, actual
START acceptance, both phases completed, zero final command, LED on, ground truth
inside finish, overall/actual budgets, wheel-command bounds, independently
observed finish, saved route and clean shutdown. Their definitions are in
[the recording helper](../src/meshmerize_simulation/scripts/match_recording.py)
and contact harness. **They do not require the referee's shortest-route estimate
or a global shortest-path certificate to pass.** They also do not impose a hard
180 s dry cutoff: the supplied rules transfer dry overtime into the overall
330 s allowance. The default run's dry phase exceeded 180 s by 1.879 s.

Recorded final passes and the later GUI failure all shut down with SIGINT,
launch return code zero and no surviving owned processes. Clean shutdown is
useful harness evidence; it does not turn an incomplete actual run into a pass.

## Route diagnostics and scoring limits

[The turn-only analysis](../reports/tonight/turn-only-analysis/analysis.json)
reports an oracle route of **6.755 m**, a learned landmark route of **6.862893 m**
and referee-driven distance of **7.165760 m** to first finish-pad entry. These
distances have different endpoints and include different physical effects.
The offline oracle-vertex audit follows a nominal 6.755 m route with no invalid
jumps. However, the simulator referee's shortest estimate is false, and the
controller's global certificate is false with eight unexplored ports. A shortest
route on this known fixture does not prove that an unseen maze has no shortcut.

The following are simulator diagnostics, **not numerical requirements stated in
the supplied competition rules**:

- Referee shortest credit uses driven distance within ±5% of the independent
  centreline minimum, together with track/start/finish conditions.
- The track diagnostic permits 25 mm centreline deviation. The supplied line is
  30 mm wide; this tolerance is not an official interpretation of acceptable
  wheel/body placement or line departure.
- The offline route audit assigns visits to oracle vertices within 40 mm. It
  does not alter the referee score or provide onboard navigation information.
- Topic gaps and rates are samples delivered to the observer, not a guarantee
  that every publisher message was delivered. Motion-state durations assign the
  interval to the preceding telemetry sample, so phase boundaries are sampled.

In the successful turn-only run, the offline audit observed no samples beyond
25 mm before first pad entry and maximum deviation of approximately 18.0 mm.
This describes that recorded trajectory only. Truth-speed peaks are reported
separately for running phases and all phases so spawn/replacement transients
are not mistaken for motor capability.

[The supplied 2026–27 rulebook](reference/Meshemerize_Problem_Statement_compressed.pdf)
gives nominal dry/actual allowances of 180/150 s and a total of 330 s. Restarts
consume the same running clock. Its score arithmetic, implemented in
[score_rules.py](../src/meshmerize_simulation/scripts/score_rules.py), is:

```text
A = 25 × dry checkpoints covered once
B = 30 for dry completion
C = 180 − dry completion time
S = 30 for shortest-path actual completion
T = 150 − actual completion time, only for shortest-path actual completion
L = 5 for the finish LED
score = A + B + C + S + T + L − penalties
```

The supplied C formula has no stated floor; the implementation allows negative
dry overtime credit. With four checkpoints, both completions, shortest actual,
LED and no penalties, score is `495 − dry − actual`: 150/100 s gives 245 points,
and 120/75 s gives 300. These conditional examples are not qualifying thresholds.
The supplied rules advance the top five teams at each zonal; local ranking and
the event maze are unknown.

The referee remains an estimate. Its automatic penalty input cannot reproduce
organizer discretion, and its LED field reflects the current indication rather
than latching historic LED credit after a later failure. Organizer timing and
judging control the actual result. Do not present failed-run score snapshots or
the provisional distance check as official awards.

## What 60 RPM means for this robot

The reported physical wheels are **67 mm diameter × 20 mm tread width**. The
labelled motor speed is 60 RPM; rated voltage and sustained loaded wheel RPM are
unknown. Gazebo still uses **49.79 mm reference-CAD wheels**, a 153.4 mm track and
a 0.15642 m/s assumed wheel cap. Its contact times are not forecasts for the
larger physical wheels.

For wheel diameter `D`, loaded wheel RPM `n`, track `B` and wheel speed `v`:

```text
v = π D n / 60
straight travel time = distance / v
ideal stationary 90° pivot time = π B / (4 v)
```

The table applies to **6.755 m travel plus sixteen quarter-turn pivots**. A
130 mm track is an illustrative prototype dimension, not a measurement.

| Loaded RPM | Wheel speed | Straight travel | 16 pivots, 130 mm track | Ideal sum, 130 mm | 16 pivots, 153.4 mm track | Ideal sum, 153.4 mm |
|---|---:|---:|---:|---:|---:|---:|
| 45 | 0.157865 m/s | 42.790 s | 10.348 s | 53.138 s | 12.211 s | 55.001 s |
| 60 | 0.210487 m/s | 32.092 s | 7.761 s | 39.853 s | 9.158 s | 41.250 s |

These sums assume the same sustained wheel speed during translation and pivots.
They exclude acceleration, braking, tyre scrub, alignment, probing, validation,
finish confirmation and supply sag. They are ideal estimates for this pivot
strategy, not universal lower bounds for all possible curved maneuvers. An
18-second actual run is impossible on this 6.755 m route at sustained 60 wheel
RPM even before turning. A shorter route in another video is a different case.

Retain the available motors while commissioning. Initial physical acceptance
targets are **dry ≤150 s and actual ≤100 s**, with total handling/recovery time
also measured against 330 s. If measured rolling speed stays near 60 RPM and
replay/turn overhead is reduced, **55–70 s actual** is a sample-specific stretch
target. At approximately 45 loaded RPM, **70–90 s actual** is a more conservative
optimization target. These are engineering goals, not achieved results or a
claim of qualification. Dry targets around 120–150 s depend on exploration and
the actual topology. Earlier 60–75 s actual guidance is likewise provisional.

The successful candidate's actual phase spent approximately 32.376 s tracking,
28.224 s probing, 26.258 s turning and 9.383 s clearing. Probing includes about
2.261 m of necessary movement: removing its state does not remove that travel.
At the current 0.125 m/s nominal speed, changing that movement from ratio 0.65
to full speed gives an ideal saving of about 9.74 s before acceleration and
recognition effects. Sixteen fixed 300 ms brake pauses account for 4.8 s.
Neither saving is achieved or guaranteed additive; faster probing already
failed regression/contact runs.

## Physical unknowns and release gates

The existing mission configuration still has `WIRING_VERIFIED=false`, zero
encoder counts per revolution and CAD geometry. Its driver uses one DIR and
one PWM signal per motor. The raw L298 needs EN plus two IN signals; the separate
bench firmware provides that interface with a different pin map. The full
mission target requires verified interface/pin allocation and working encoders.
Its IMU is enabled by default; encoder-heading mode, if selected, still requires
encoders and repeated turn/loop tests. See
[hardware_config.hpp](../src/meshmerize_firmware/include/hardware_config.hpp),
[mission firmware](../src/meshmerize_firmware/src/main.cpp) and
[bench_config.hpp](../src/meshmerize_firmware/include/bench_config.hpp).

Before promotion to a physical/event configuration:

1. Measure motor rating/terminal voltage, unloaded and rolling RPM, startup and
   rolling current, left/right mismatch, useful duty range and stopping distance.
   Repeat power tests near the intended battery's depleted state. The 4×AAA
   holder does not establish battery chemistry or adequate current delivery.
2. Verify motor/logic rails, driver/regulator behavior, sensor polarity/voltage
   conditioning, contrast/noise, effective wheel radius, track, sensor pitch,
   height/offset, mass and support/contact geometry. Record instrument conditions
   in [the measurement template](../src/meshmerize_firmware/tools/measurement_template.json).
3. Verify GPIO uniqueness and forward/reverse/stop behavior, encoder counts/signs,
   heading polarity, startup inhibition, stale-input handling and physical STOP.
   Bench verification flags remain false until their measurements are complete.
4. Diagnose the latest replay-distance mismatch without replacing observation
   with stored-map assumptions. Retest old-junction recrosses, short adjacent
   junctions, loops, shortcuts, dead ends, finish recognition and map persistence.
5. Run repeated contact tests on the main fixture and altered topologies, then
   physical straight/corner/T/cross/short-edge/dead-end/pad trials. Aim for ten
   consecutive complete physical matches on the main test track and successful
   altered-maze trials. This is an engineering acceptance target, not a
   statistical guarantee of event reliability.
6. Freeze the exact firmware/configuration proven by those tests before bot
   deposit. Verify the 220 mm cube limit, onboard power with no point-to-point
   voltage above 24 V, single-switch start, red finish LED and autonomous operation
   without a laptop or radio. The supplied rules prohibit code changes after
   deposit. Check registration notices for organizer updates.

## Reproduce the software checks and recorded workflow

Run from the workspace root with ROS 2 Jazzy and the documented dependencies.
The build installs resources through their owning packages; no workspace-root
`PYTHONPATH` is needed. The following commands rebuild/test software and compile
firmware; they do not upload firmware or command a real motor.

```bash
cd /mnt/faststorage/MAZE
./scripts/build_workspace.sh
source scripts/ros_environment.sh
source_workspace_overlay

colcon test --packages-select meshmerize_controller meshmerize_core \
  meshmerize_simulation meshmerize_firmware --python-testing pytest
colcon test-result --verbose

pio run -d src/meshmerize_firmware -e esp32dev -e bench_esp32dev

ros2 run meshmerize_simulation verify_controller.py \
  --output-dir reports/reproduction/planar
ros2 run meshmerize_simulation benchmark_controller.py --seeds 5 \
  --output-dir reports/reproduction/experiments
```

Use a fresh output directory for each contact match or benchmark; those tools
reject nonempty directories. The standalone planar verifier can overwrite its
named result files, so also choose a new path for it. The shared
[`check_controller.sh`](../scripts/check_controller.sh) runs colcon checks and
then the planar verifier into its fixed `kinematic_final` path.

```bash
# Short contact fixture; automatic dry, replacement and actual.
./scripts/run_match.sh --smoke --output-dir reports/reproduction/smoke

# Full default-profile contact match.
./scripts/run_match.sh --output-dir reports/reproduction/default

# Experimental turn-only profile. A later GUI replay failed; preserve failures.
./scripts/run_match.sh --gui \
  --params-file src/meshmerize_bringup/config/tonight_candidate.yaml \
  --output-dir reports/reproduction/turn-only-gui

# Analyze a successful saved match; this is an offline diagnostic.
ros2 run meshmerize_simulation analyze_match.py \
  reports/tonight/gazebo-turn-only-final \
  --output-dir reports/reproduction/turn-only-analysis
```

`run_match.sh` delegates to the installed `verify_mission_gazebo.py`. Defaults
are a 335 s simulation deadline, 600 s wall deadline, 60 s startup wait and 1 s
replacement settle interval; completion checks still impose the 330 s match
budget. Supported options include `--gui`, `--smoke`, `--no-bag`,
`--record-images`, the four timing options, `--output-dir` and `--params-file`.
A custom fixture must supply **both** `--world` and `--layout`; the model/world
and oracle layout must describe the same geometry.

Each contact run writes `mission_results.json`, `SUMMARY.md`, input copies and
SHA256 provenance, status/events/score JSONL, telemetry/ground-truth CSV, ROS and
launch logs, session graph/route and MCAP unless `--no-bag` is selected. Raw
camera images enter MCAP only with `--record-images`; first phase sensor frames
are saved separately. The harness attempts zero command and bounded cleanup on
failure. Exit failure and a partial trace must remain classified as failure.

For a live match, inspect its printed output path and source that run's
`run_environment.sh` in a second terminal. It supplies the matching DDS domain,
Gazebo partition and installed overlay. The automatic harness owns transport
isolation, replacement and START calls. See
[the simulation guide](END_TO_END_SIMULATION.md) for manual services and bag
inspection. For real-device capture, follow the bench guide's wiring/verification
sequence; the serial logger alone cannot measure motor RPM, current or torque.
