# Orchestrated review: keep 60 RPM motors for Hyderabad

User constraints: Hyderabad zonal on 11 October 2026; lab access tomorrow;
available geared 60 RPM motors with wheel encoders; reported 67 mm diameter,
20 mm wide rubber wheels, ESP32 Devkit, six-channel RLS-06, L298 ZX-040,
4×AAA holder with unknown cells and a 3D printer.

The root agent coordinated three read-only reviews: controller behaviour,
hardware commissioning, and independent timing/scoring calculations. Ruflo tools
were searched but unavailable; the built-in collaboration agents performed the
parallel reviews. Runtime files, wiring and devices were not changed.

## Decision

Keep the available motors and wheels for this zonal. This avoids sourcing and
mechanical rework. A reliable completion attempt is a reasonable goal; qualifying
or winning cannot be established from motor RPM or our simulation.
Encoder availability is reported, but A/B quadrature compatibility, electrical
levels, counts per wheel revolution and direction signs remain unverified.

## Timing cross-check

Our sample route is 6.755 m with sixteen observed approximately 90-degree turns.
`v = pi * wheel_diameter * loaded_RPM / 60`.
Each ideal stationary quarter-turn takes `pi * wheel_track / (4 * v)`.

| Loaded RPM | Wheel speed | Straight-only time | Ideal travel + pivots, 130 mm track | Same, 153.4 mm track |
|---|---:|---:|---:|---:|
| 60 | 0.21049 m/s | 32.09 s | 39.85 s | 41.25 s |
| 45 | 0.15787 m/s | 42.79 s | 53.14 s | 55.00 s |

These estimates exclude acceleration, braking, validation, line correction and
supply sag; assume identical straight/pivot wheel speeds; and apply to the current
pivot strategy. 130 mm is illustrative, while 153.4 mm is the reference-CAD track.
The physical track is not yet measured. At 60 loaded RPM, narrowing these tracks
saves only about 1.4 s over sixteen ideal turns; do not rush a chassis redesign
for that saving. The sample cannot take 18 s at 60 loaded RPM even without turns.

## Commissioning before optimization

- Correct the physical profile: wheel effective radius, track, sensor pitch,
  height/offset, counts and measured loaded limits. Current simulation uses
  49.79 mm CAD wheels and must not be presented as calibrated 67 mm hardware.
- Populate the mission controller configuration explicitly. The current firmware
  propagates wheel cap/track, while other motion/geometry values retain defaults.
- Add the selected raw-L298 mission driver interface: EN PWM plus two IN controls
  per motor, explicit coast/stop, disabled enables through reset, and a verified
  conflict-free GPIO map. The current DIR/PWM interface and bench GPIO allocation
  cannot be interchanged directly with the encoder-equipped mission wiring.
- Verify reported encoder A/B signals and counts, then repeated turns/closed loops.
  IMU heading can be omitted only if encoder heading is demonstrated to work.
- Measure cell chemistry, actual motor-terminal voltage, startup sag, both-motor
  loading, resets and braking. A 4×AAA holder does not establish usable power.

## Smallest performance experiments

1. Keep turn gain 4.0 and probe ratio 0.65 for commissioning; this candidate has
   existing seeded/contact evidence on the CAD model.
2. Once stopping is measured, trial the 300 ms pause at 200 ms and then 150 ms,
   keeping other variables fixed. Halving sixteen pauses offers at most 2.4 s
   before physical settling differences.
3. Trial angular limit 1.5, 1.8 and 2.0 rad/s separately. Higher values require
   measured traction, current, heading and settling evidence.
4. Raise straight speed only within measured rolling limits with steering and
   braking headroom. Do not turn the motor's 60 RPM label into measured capability.
5. Consider moving validation through learned junctions after the baseline works.
   Earlier faster probing failed; keep these cases as regressions.

Actual probing includes 2.261 m of necessary travel. At the existing 0.125 m/s
nominal speed, removing the 0.65 slowdown on this travel offers approximately
9.74 s, not the entire observed 28.2 s probe duration. Preserving independently
observed ports, distance validation and consistent axle landmarks is essential.

## Conditional goals and evidence

Start with dry <=150 s / actual <=100 s on the sample, restoring margin relative
to 177.119/96.138 s CAD evidence. With rolling speed near 60 RPM, 55–70 s actual
is a provisional optimization goal; at about 45 RPM, 70–90 s is more conservative.
Keep dry 120–150 s as an initial target, subject to exploration topology.

Under the supplied rules, four checkpoints, both completions, shortest actual,
LED and no penalty give `score = 495 - dry - actual`. 150/100 yields 245;
120/75 yields 300. These are conditional score examples, not qualification marks.
Top-five qualification depends on other teams and organizer judging.

Before promotion: repeated measured straight/pivot/junction trials, ten consecutive
full dry/actual matches on the main test layout, and successful tests on at least
two altered layouts. Record failures alongside median/worst times. Preserve
strict replay checks and finish LED; freeze the best validated build before
deposit. These engineering trials do not establish statistical certainty.

Evidence:
[current implementation](../../tonight/IMPLEMENTATION.md),
[timing audit](../../tonight/turn-only-analysis/BASELINE.md),
[active plan](../../../docs/PERFORMANCE_IMPROVEMENT_PLAN.md),
[bench guide](../../../docs/BENCH_TEST_AND_PROTOTYPE.md),
[supplied rules](../../../docs/reference/Meshemerize_Problem_Statement_compressed.pdf).
