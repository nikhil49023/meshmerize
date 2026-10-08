# Tonight’s implementation and evidence

The lab workflow is implemented. No hardware was powered, flashed or measured.
Start with [the bench guide](../../docs/BENCH_TEST_AND_PROTOTYPE.md),
[wiring diagram](../../docs/bench_wiring.svg) and
[adjustable prototype layout](prototype/layout.svg).

## What changed

- Saved-match analysis separates tracking, probing, turning and clearing time;
  audits driven distance, off-track samples, unresolved ports and oracle-vertex
  route topology. The original trace follows the nominal 6.755 m shortest route,
  while its 7.170 m driven trace exceeds the simulator's provisional 5% tolerance.
  Neither that tolerance nor the 40 mm offline vertex audit radius is an official
  competition judging rule. See [baseline analysis](baseline/BASELINE.md).
- Motion parameters now support controlled probing/turn experiments while
  preserving default speeds and braking pause. Junction arming requires centered,
  aligned tracking. Known long edges reject an immediate old-junction recross
  while clearing. Wrong replay ports/distances still stop; diagnostics show both
  expected and observed evidence.
- Referee scoring follows the literal supplied C formula, including a negative
  dry-time bonus on overtime. Running-phase truth-speed peaks exclude spawn and
  handler-replacement spikes; raw all-phase peaks remain separately available.
- A separate L298 bench firmware uses EN plus two IN pins per motor, bounded PWM
  bursts, physical STOP, keepalive timeout, rollover-safe timing and independent
  motor/sensor verification gates. A host logger saves JSONL, CSV and serial text.
- Blank motor/sensor/rolling worksheets and a measurement JSON template await
  real values. The adjustable OpenSCAD study preserves the reference CAD and
  guesses no motor/sensor screw pattern. Five 2–6 mm reference blocks are ready
  as [STLs](print_trials/manifest.json); [mesh validation](print_trials/validation.json)
  confirms dimensions, positive volume, winding and watertightness.

## Controller experiments

[Final controlled benchmark](experiments-release/EXPERIMENTS.md) runs four
variants on one topology with five explicit stress seeds. It does not establish
performance on twenty different mazes. Baseline and turn-only completed five of
five cases; faster probing and combined settings completed only three of five.
Incomplete runs are excluded from timing comparisons and are not promoted.

Three early faster-probe Gazebo runs were rejected and their logs retained:
[first replay mismatch](gazebo-candidate-01/SUMMARY.md),
[turn timeout](gazebo-candidate-02/SUMMARY.md), and
[diagnosed replay mismatch](gazebo-candidate-03/SUMMARY.md).
These failures are why `tonight_candidate.yaml` retains probe ratio 0.65 and
tests only turn gain 4.0. Its wheel cap and 300 ms braking pause are unchanged.

The final turn-only candidate completed the full contact match in
**177.119 s dry / 96.138 s actual / 274.419 s total**, with all fourteen
completion checks passing and clean shutdown.
[Gazebo evidence](gazebo-turn-only-final/SUMMARY.md),
[route and timing audit](turn-only-analysis/BASELINE.md).
It remains an experimental CAD profile, not calibrated physical firmware.

A subsequent GUI run of the same turn-only profile completed dry in
**176.738 s** but stopped **32.018 s into actual** with `REPLAY_MISMATCH`.
[Later GUI failure](../matches/20261008-210919-307877/SUMMARY.md).
The strict check stopped the robot and cleanup succeeded. The earlier pass
therefore does not establish repeatable contact replay; diagnosing this later
failure is required before promoting the profile.

The final default-profile match also passed all fourteen checks at
**181.879 s dry / 98.878 s actual / 281.899 s total**.
[Default-profile evidence](gazebo-baseline-final/SUMMARY.md),
[default route audit](baseline-final-analysis/BASELINE.md).
The turn-only candidate saved 4.760 s dry and 2.740 s actual (7.480 s overall)
in this comparison. These are one full contact run per final profile, supported
by the five-seed planar tests; they are not a physical reliability distribution.
The default motion parameters remain conservative. To run the candidate:

```bash
cd /mnt/faststorage/MAZE
./scripts/run_match.sh --params-file src/meshmerize_bringup/config/tonight_candidate.yaml
```

## Checks and practical limits

- Six ROS packages build. Both `esp32dev` and `bench_esp32dev` compile:
  [PlatformIO log](firmware_build.log).
- Colcon reports 24 test results, zero errors/failures/skips. This includes
  **54 controller assertions**, **14 bench policy assertions**, and the Python
  adapter, recording, scoring, timing and serial-host checks:
  [test log](tests.log), [test result summary](test_results.log).
- Wiring SVG and the layout preview were inspected; height-block meshes were
  validated. OpenSCAD itself is not installed, so final slotted-base rendering
  and fitted-mount export are pending actual dimensions and CAD verification.
- The simulation still uses 49.79 mm reference-CAD wheels. Your 67 × 20 mm wheels,
  loaded RPM, battery sag, driver loss, sensor voltages and support dynamics
  need tomorrow’s measurements. Encoders and heading feedback remain required
  for commissioning the full mission firmware; bench tests do not require them.

For this sample, **120–150 s dry / 60–75 s actual** are provisional engineering
targets, not published winning times. At 60 loaded RPM with 67 mm wheels, the
straight-only bound is 32.1 s for 6.755 m. A shortest-path completion matters
before actual-time bonus credit. See the guide for the supplied score formula.
