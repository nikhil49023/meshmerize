# Match baseline analysis

Source: `/mnt/faststorage/MAZE/reports/matches/harness-full-20261008-01`

Dry: **181.831 s**. Actual: **98.877 s**.

| Phase | Track | Probe | Turn | Clear | Reacquire | Recover |
|---|---:|---:|---:|---:|---:|---:|
| DRY_RUN | 58.359 s | 48.625 s | 54.906 s | 20.030 s | 0.000 s | 0.000 s |
| ACTUAL_RUN | 32.419 s | 28.561 s | 28.237 s | 9.603 s | 0.000 s | 0.000 s |

Previous telemetry sample owns the interval until the next sample; phase boundaries are sampled.

Oracle route to first pad entry: 6.755 m; learned route to the controller's finish landmark: 6.853 m; referee-driven distance: 7.170 m (+6.15%). These endpoints are not identical.

Independent shortest-path check: **False**. Global certificate: **False**, with 8 unknown ports.

Before first pad entry, 0 of 9859 truth samples are beyond the referee's 25 mm centerline tolerance. Maximum deviation: 17.6 mm.

Actual driven distance apportioned by sampled motion state: TRACK 3.904 m, PROBE 2.289 m, TURN 0.210 m, CLEAR 0.768 m. This includes physical drift while turning/braking; state boundaries are sampled.

An additional offline audit maps successive visits within 40 mm of oracle vertices. Its nominal route distance is 6.755 m; topological shortest check: **True**, with 0 unmatched jumps. This is a separate diagnostic, not a changed score or proof for an unknown maze.

The simulator uses a provisional 5% driven-distance tolerance; the supplied rules do not specify that numerical tolerance. Distance inflation and off-track samples can therefore withhold this simulator estimate even when the learned graph chooses its shortest route. Unknown ports separately prevent proof that no unseen shorter route exists. Do not attribute both to Dijkstra.

Experiment order: probe-speed ratio; turn feedback gain; combined candidate. Keep nominal speeds, wheel cap, braking pause and finish confirmation fixed.

CAD/contact model and sensor proxy; no measured motor curve, battery sag or ESP32 timing.
