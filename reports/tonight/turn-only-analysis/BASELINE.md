# Match baseline analysis

Source: `/mnt/faststorage/MAZE/reports/tonight/gazebo-turn-only-final`

Dry: **177.119 s**. Actual: **96.138 s**.

| Phase | Track | Probe | Turn | Clear | Reacquire | Recover |
|---|---:|---:|---:|---:|---:|---:|
| DRY_RUN | 59.158 s | 48.400 s | 50.135 s | 19.566 s | 0.000 s | 0.000 s |
| ACTUAL_RUN | 32.376 s | 28.224 s | 26.258 s | 9.383 s | 0.000 s | 0.000 s |

Previous telemetry sample owns the interval until the next sample; phase boundaries are sampled.

Oracle route to first pad entry: 6.755 m; learned route to the controller's finish landmark: 6.863 m; referee-driven distance: 7.166 m (+6.08%). These endpoints are not identical.

Independent shortest-path check: **False**. Global certificate: **False**, with 8 unknown ports.

Before first pad entry, 0 of 9585 truth samples are beyond the referee's 25 mm centerline tolerance. Maximum deviation: 18.0 mm.

Actual driven distance apportioned by sampled motion state: TRACK 3.884 m, PROBE 2.261 m, TURN 0.243 m, CLEAR 0.777 m. This includes physical drift while turning/braking; state boundaries are sampled.

An additional offline audit maps successive visits within 40 mm of oracle vertices. Its nominal route distance is 6.755 m; topological shortest check: **True**, with 0 unmatched jumps. This is a separate diagnostic, not a changed score or proof for an unknown maze.

The simulator uses a provisional 5% driven-distance tolerance; the supplied rules do not specify that numerical tolerance. Distance inflation and off-track samples can therefore withhold this simulator estimate even when the learned graph chooses its shortest route. Unknown ports separately prevent proof that no unseen shorter route exists. Do not attribute both to Dijkstra.

Experiment order: probe-speed ratio; turn feedback gain; combined candidate. Keep nominal speeds, wheel cap, braking pause and finish confirmation fixed.

CAD/contact model and sensor proxy; no measured motor curve, battery sag or ESP32 timing.
