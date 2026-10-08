# Performance improvement plan: Hyderabad Meshmerize

Prepared 8 October 2026. Hyderabad is listed for **11 October 2026 at JNTU
Hyderabad**, including Meshmerize, in the
[organizer's announcement](https://www.linkedin.com/company/techfest).
The [official competition listing](https://techfest.org/competitions/hack-aI/register)
also lists Hyderabad on 11 October. Reporting time and registration details need
the team's registration notice. This leaves 9–10 October for lab work.

The immediate objective is a physically commissioned robot that completes both
runs reliably within the supplied limits. A later development objective is to
approach the linked video's reported **41 s dry / 18.011 s actual** on a measured,
comparable route. Those numbers are neither a guaranteed winning threshold nor a
forecast for the Hyderabad maze. Budget has not been supplied; part choices stay
conditional on measurements and local availability.

## Active zonal decision: keep the available 60 RPM motors

The user reports that the lab motors have mounted gears and wheel encoders.
Keep these motors and the existing 67 × 20 mm rubber wheels for Hyderabad. Faster
motors are a later development option. Encoder availability is now reported;
encoder type, signal levels, counts, signs and rolling performance still need lab
verification. The current firmware expects two-channel quadrature feedback.

Three parallel reviews covered controller behaviour, hardware commissioning and
timing. Their consolidated findings are in the
[60 RPM review](../reports/planning/meshmerize-improvements/60RPM_REVIEW.md).
For the two lab days, prioritize a working physical profile and driver interface,
then bounded turn/speed parameter trials. Major replay architecture changes are
secondary to the first successful physical baseline.

Initial sample-maze acceptance targets are **dry <=150 s / actual <=100 s**.
If measured rolling speed remains near 60 RPM, aim toward **55–70 s actual** after
improvement; near 45 loaded RPM, **70–90 s actual** is more conservative. These
are engineering goals, not forecasts or qualifying thresholds. Dry exploration
initially targets 120–150 s and depends on the actual topology. Reduce these
targets only when successful physical results justify doing so.

Keep the validated probe ratio 0.65 and turn gain 4.0 for initial commissioning.
After measuring braking, trial pause 0.30 ->0.20 ->0.15 s and angular cap
1.5 ->1.8 ->2.0 rad/s **separately**, testing after each change. The fixed pauses
can offer at most 2.4 s if halved over the sample's sixteen turns, before dynamic
effects. Treat these as experiments, not prevalidated settings.

A later GUI run of this candidate failed actual replay after a successful dry
run. [Failure evidence](../reports/matches/20261008-210919-307877/SUMMARY.md).
Diagnose that mismatch and establish repeated contact replay before treating this
candidate as reliable or conducting more aggressive performance experiments.

## Evidence and the actual bottlenecks

[Latest contact simulation](../reports/tonight/IMPLEMENTATION.md):
177.119 s dry / 96.138 s actual. This is the reference-CAD robot, with 49.79 mm
wheels, rather than a calibrated model of the physical 67 × 20 mm wheels.
[Detailed audit](../reports/tonight/turn-only-analysis/BASELINE.md):

| Actual-run state | Time | Interpretation |
|---|---:|---|
| Tracking | 32.376 s | Ordinary line travel |
| Probing | 28.224 s | About 2.261 m of necessary travel, performed slowly |
| Turning | 26.258 s | 16 observed turns, approximately 90 degrees each |
| Clearing | 9.383 s | About 0.777 m while leaving junctions |

Removing a PROBE state cannot remove its entire 28 s: the robot still has to
advance from sensor detection to the junction landmark. At the current 0.125 m/s
nominal speed, traversing 2.261 m at full speed rather than the 0.65 probe ratio
saves approximately **9.74 s**, ignoring acceleration and tracking changes.
Sixteen fixed 300 ms turn pauses account for approximately **4.8 s**. Neither
quantity is an achieved saving or an independent additive guarantee.

Earlier faster-probe settings failed contact and seeded tests. Keep those cases as
regressions; do not promote a faster run that skips a junction or loses replay.

## Physical feasibility and motor selection

For wheel diameter D and sustained loaded wheel RPM n,
`v = pi * D * n / 60`. For an in-place 90-degree pivot at wheel track B,
`t90 = pi * B / (4 * v)` at constant, opposite wheel speeds.

The table uses our **6.755 m sample route, 16 quarter-turn pivots, 67 mm wheels,
and an illustrative 130 mm wheel track**. It assumes the same wheel speed during
translation and pivots. It excludes acceleration, braking, line corrections,
validation, finish confirmation and supply sag. It is an ideal estimate for this
pivot strategy, not a universal lower bound for every possible curved manoeuvre.

| Sustained loaded RPM | Wheel speed | Straight travel | 16 ideal pivots | Ideal sum |
|---|---:|---:|---:|---:|
| 45 | 0.158 m/s | 42.79 s | 10.35 s | 53.14 s |
| 60 | 0.210 m/s | 32.09 s | 7.76 s | 39.85 s |
| 120 | 0.421 m/s | 16.05 s | 3.88 s | 19.93 s |
| 150 | 0.526 m/s | 12.84 s | 3.10 s | 15.94 s |
| 180 | 0.631 m/s | 10.70 s | 2.59 s | 13.28 s |

For an 18 s target under these assumptions, allowing 2–4 s for other overhead
requires approximately **149–171 loaded RPM**. A provisional selection target of
**150–180 loaded RPM** therefore has a mathematical basis, but achievable torque,
traction, braking and sensing must be measured. A catalogue motor labelled 150 or
180 RPM at no load may not meet that target when rolling. Recalculate if wheel
diameter, track, route or turn strategy changes. Do not overvolt the existing
unknown-rated motors to chase these values.

Keep the present rubber tyres for the first prototype. Printed mounts or hubs can
adapt a verified shaft; confirm fit and runout. Larger wheels are not the first
speed improvement: they increase torque demand and packaging size.

## Immediate commissioning dependencies

The existing full firmware is not ready for the listed hardware:

- `hardware_config.hpp` still has CAD wheel radius/track, unmeasured speed limits,
  `ENCODER_TICKS_PER_REV=0`, and `WIRING_VERIFIED=false`.
- `main.cpp` uses one DIR and one PWM signal per motor. The raw L298 ZX-040 needs
  EN and two direction inputs per motor. The separate bench target already has
  that interface; the mission target needs a verified driver backend and a new,
  conflict-free pin allocation.
- The current controller needs wheel odometry. Verify the reported encoders have
  suitable A/B feedback and measure quadrature counts per wheel revolution,
  electrical levels and direction signs. Configure the existing geared motors
  from those measurements.
- The firmware defaults to an IMU. If no suitable IMU is available, its existing
  encoder-heading mode can be considered only after repeated pivot and loop tests.
  Disabling an IMU does not remove the encoder requirement.

These feedback requirements come from this implementation. Other competition
robots can use other designs. An IR-only controller would be a substantial
alternative that needs its own loop, dead-end, replay and turn validation; it is
not a configuration shortcut around the current readiness gate.

Use the [existing bench guide](BENCH_TEST_AND_PROTOTYPE.md) for wiring checks and
the bounded diagnostic firmware. Record unloaded and rolling performance
separately. The 4×AAA holder is a possible test source only after identifying its
cells and measuring loaded voltage; its shape does not establish adequate power.

## Work order for 8–11 October

### Tonight, 8 October: prepare and protect the reference

1. Retain the current controller and its passing traces as the comparison profile.
2. Prepare two separate changes for implementation: mandatory driver/physical
   configuration support, and optional replay performance work. Driver correctness
   takes priority for this zonal.
3. Inventory available encoders, heading sensor, regulator, battery, driver,
   connectors, fasteners and motor specifications. Arrange lab access and compatible
   parts without assuming delivery before Sunday.
4. Prepare the component measurement sheets, adjustable sensor mount and test track
   pieces: straight, corner, T, cross, short consecutive junctions, dead end and pad.
   The height trial blocks are ready; fitted mounts depend on measured dimensions.
5. Specify altered-maze regression cases before changing replay behaviour. Test
   assets and oracle answers belong to the harness, never the navigator or firmware.

### Friday, 9 October: measure, assemble and make the baseline work

Morning lab work:

1. Identify motor rating and battery chemistry; verify rails and sensor output
   conditioning before connecting ADC inputs. Measure sensor contrast/noise at
   several heights and lighting conditions.
2. Characterize both motors: terminal voltage, duty, RPM and current on a stand,
   followed by rolling tests. Capture startup voltage minima with suitable logging.
3. Measure braking distance, minimum useful duty, motor mismatch, wheel/shaft fit,
   track, component footprints and proposed mass. Identify encoder counts/signs and
   heading polarity.
4. Decide the power/driver/feedback configuration. If the reported encoders are
   incompatible or onboard power is inadequate, record the commissioning issue;
   do not assume availability establishes a working feedback or power system.

Afternoon and evening:

1. Build the light adjustable base with low battery placement and supported sensor
   height. Select wheel track from actual clearance and stability tests.
2. Implement the selected mission driver interface, verify pin uniqueness and
   forward/reverse/stop semantics, then load measured geometry and conservative
   limits. Keep the same shared C++ controller for ROS and ESP32.
3. Verify distance/heading on a measured straight and repeat left/right 90-degree
   and 180-degree turns. Test junction recognition and finish detection before a
   full maze.
4. Complete a physical dry run and actual replay with the conservative controller,
   onboard power and the start button. Preserve logs and investigate every mismatch.

### Saturday, 10 October: improve only what can be validated

1. If baseline commissioning is incomplete, continue that work first.
2. If it is stable, trial measured turn/speed parameters one at a time. Keep the
   proven probe ratio. A new replay implementation is optional only if sufficient
   time remains for its complete regression and physical validation.
3. Test contact simulation on the training layout and altered layouts, then test
   the physical robot on the full track and at least two altered topologies.
4. Aim for ten consecutive successful full dry/actual matches on the main test
   layout, plus successful altered-maze trials. This is an engineering acceptance
   target, not statistical proof of event reliability.
5. Freeze the best validated firmware/configuration before travel and bot deposit.
   Keep a tested spare power arrangement and the evidence identifying that build.
   A large motor/chassis redesign belongs after the zonal if it cannot be fully
   commissioned and retested by this point.

### Sunday, 11 October: run the validated configuration

Confirm reporting instructions from the registration notice. The event bot uses
onboard power, the start switch, learned onboard memory and the red finish LED.
Follow the supplied 220 mm cube / 24 V limits and one-minute calibration provision.
No arena map is preloaded, and no laptop/radio participates in navigation.
The supplied rules prohibit code changes after bot deposit and keep the match
clock running through restarts. See the
[supplied rulebook](reference/Meshemerize_Problem_Statement_compressed.pdf).

## Software improvements in implementation order

### 1. Calibrated physical profile and driver support

Files: `meshmerize_firmware/include/hardware_config.hpp`, firmware driver helpers
and `src/main.cpp`; bringup `config/`; description models; simulation fixtures.

Start from the reported 33.5 mm nominal wheel radius; measure effective rolling radius, track,
sensor pitch/offset/height, loaded speed, acceleration, braking and per-motor
response. Include measured motor/power limitations in the simulator. Separate
reference-CAD and physical profiles and make every report identify its profile.
Allocate GPIOs after selecting the driver's real control interface and feedback
devices. Keep startup inhibition, timeout and STOP behaviour meaningful on that
interface.

### 2. Learned-route replay that validates while advancing

Files: shared `controller.hpp`, its tests, native API/adapter, telemetry.

Dry mode discovers topology. Actual mode already knows the next learned node,
incoming edge, expected ports and outgoing direction. Collect observed junction
evidence while advancing; cross a verified straight-through junction without a
fresh low-speed exploration cycle. Slow and position the axle for a required turn.

Keep a consistent junction-centre landmark in dry and actual modes. Detecting with
the forward sensor is not the same as arriving with the axle. Validate expected
edge distance, heading and independently observed ports; do not fabricate observed
ports from the learned map. Missing/ambiguous evidence requires a bounded slow
scan or stop. Unexpected topology remains a replay mismatch.

Handle short edges, old-junction recrosses, adjacent wide junctions, dead ends and
the finish pad explicitly. Preserve finish confirmation and LED behaviour. If the
landmark or persisted route format changes, version it and reject incompatible
snapshots; never silently reinterpret an old map.

### 3. Feedback-based turns and speed profiles

Replace the fixed pause with braking/settling based on measured wheel and heading
motion. Use a bounded acceleration/deceleration turn profile, then line
reacquisition. Raise angular limits only when motor response and sensor/heading
latency support them. The current 1.5 rad/s turn cap is another explicit limit.

On a known segment, accelerate on straight tape and brake before the next turn.
Use `d_stop = v * latency + v*v / (2 * measured_deceleration) + margin` and keep
both wheel commands within measured limits. For example, 0.5 m/s, 10 ms latency
and 1 m/s² deceleration require 130 mm before adding margin. A short sensor offset
alone cannot provide that lookahead; learned edge distance must trigger earlier
braking. Dry exploration uses a more conservative speed.

Start with the existing 50 Hz loop and measure its worst-case timing. A 200 Hz
loop is a candidate after ADC, I2C and logging latency are characterized; changing
the period alone does not establish better control. Prevent logging from delaying
motor updates. Tune wheel feedforward/deadband and closed-loop speed per motor.

### 4. Dry exploration and shortest-route quality

Keep loop-aware graph exploration and Dijkstra. Optimize physical traversal and
frontier selection before optimizing computation on this small graph. Among
equally short validated routes, prefer fewer turns; do not deliberately choose a
longer route for speed when shortest-path credit is required.

Our current sample follows the oracle's nominal shortest topology, but eight
unresolved ports prevent a global certificate. Add mazes where an unexplored loop
contains a shorter route. Evaluate how exploration policy changes coverage,
distance, shortest-route success and time. The dry run ends at the finish pad;
do not plan further exploration after completing it.

Checkpoint credit is 25 each under the supplied rules. A detour's incremental
dry-time cost must be compared with its credit and its effect on mapping and
remaining match time. Do not hardcode event checkpoint positions or assume the
sample maze is the event maze.

## Hardware development after the baseline is reliable

Retain ESP32 and the six-channel array initially. Trial the sensor near the
manufacturer's approximately 3 mm height, using measured contrast under the
actual lights. A shorter offset can reduce positioning distance, but must also
satisfy braking and junction-observation needs.
[RLS-06 manual](https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf).

For a speed upgrade, select matched encoder-equipped geared motors from required
**loaded** speed, torque, startup current, shaft fit and mass. Vendor data distinguishes
no-load speed from torque/current performance; our robot must supply its own load
measurements. [Motor selection reference](https://www.pololu.com/file/0J1487/pololu-micro-metal-gearmotors-rev-6-2.pdf).

Prefer a low-loss driver compatible with the measured motor voltage/current and
ESP32 logic. DRV8833 and TB6612FNG are candidates, not an approved bill of materials:
DRV8833 operates at 2.7–10.8 V and its continuous-current capability depends on
package and thermal design; TB6612FNG has separate logic/motor supply requirements
and pulse-limited peak-current ratings. Verify the actual breakout board rather
than selecting by its advertised peak number.
[TI datasheet](https://www.ti.com/lit/ds/symlink/drv8833.pdf),
[Toshiba datasheet](https://toshiba.semicon-storage.com/info/datasheet_en_20141001.pdf?did=10660).
The L298's voltage loss is a measurement priority.
[ST datasheet](https://www.st.com/resource/en/datasheet/l298.pdf).

Select a battery and regulated logic rail from measured simultaneous motor-start
current, usable energy, voltage sag and motor rating. Verify at both fresh and
partly discharged states. Do not select battery chemistry/cell count from the
holder alone. Print fitted mounts after these component choices are settled.

## Acceptance evidence and promotion gates

Record full-match completion, route/topology correctness, per-state time, driven
distance, turn settling/reacquisition, tracking error, missed/duplicate junctions,
wheel-speed saturation, resets, supply minima and controller timing. Report median,
worst completed time and failures together; never exclude failures from reliability.

For the longer development stage, build at least ten distinct training/test
topologies including loops, shortcuts, dead ends, short edges and start/finish
variations. Run at least five explicit noise/response seeds per topology. Keep a
subset out of tuning. Then run full Gazebo contact matches on multiple layouts
and confirm the physical robot's repeated results. Include stale sensor/heading,
encoder loss, wrong route signature, restart and power-reset behaviour.

The simulator's 5% driven-distance and 25 mm tracking tolerances are provisional
diagnostics, not official judging rules. Evaluate nominal shortest topology and
physical tracking separately; do not change referee tolerances just to claim a
performance improvement. No oracle data may enter navigation.

Promote a candidate only after it passes controller regressions, multi-layout
simulation, both firmware builds and relevant physical trials. Every report records
controller version, parameters, map/test seed, physical geometry and power state.
Keep runtime packages under `src/`, installed assets in their owning ROS package,
development tools in simulation, and measurement evidence in `reports/`.

For the upgraded measured robot, **40–60 s dry / 18–25 s actual** are initial
sample-maze aspirations. Set final targets from measured path lengths, turn counts
and hardware dynamics. These apply to a later faster-motor development stage,
not the active 60 RPM zonal configuration or a published winning threshold.

## Ready-to-use baseline commands

From the workspace root, choose a fresh match output directory:

```bash
./scripts/check_controller.sh
./scripts/run_match.sh \
  --params-file src/meshmerize_bringup/config/tonight_candidate.yaml \
  --output-dir reports/matches/improvement-reference-new
pio run -d src/meshmerize_firmware -e esp32dev -e bench_esp32dev
```

These commands validate the current software baseline. The improvements above
are planned work; they have not been implemented or physically validated by this
planning task. The bench guide contains tomorrow's bounded capture commands.
