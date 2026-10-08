# Linked Meshmerize video: comparison with our prototype

Source: https://www.youtube.com/watch?v=1XNoyT62jkc

The video was retrieved and inspected as local frames. YouTube metadata identifies
Dyoraa Robotics as the uploader, publication date 2025-12-24 and a title claiming
sixth place in Asia at Meshmerize 2025. That ranking is an uploader claim, not an
independently verified organizer result.

## Timing evidence

The opening card at video time 2.5 s reports **41 s dry / 18.011 s actual**.
The actual-run overlay rounds the latter to 18 s. This link does not report a
32 s dry run. These are uploader-reported times; the footage does not provide
an organizer stopwatch with which to independently establish official timing.

See [opening card](frame-002.5s.jpg) and
[exact-time boundary frames](timing-boundaries.jpg).
`contact-sheet.jpg` is an overview; its fps-filter labels are output timestamps,
not exact source-frame times. Use the individually sought frames for timestamps.

Our final contact simulation reports 177.119 s dry / 96.138 s actual.
The video is approximately 4.3 times faster in dry and 5.3 times faster in actual
on the reported numbers. This is a timing comparison, not a controlled comparison
of equal route length, arena dimensions, scoring or hardware.

## What the footage establishes

- A compact physical robot follows white lines and performs quick turns.
- The actual run passes several junctions with little visible hesitation.
- Motor model, loaded RPM, driver, battery, sensor count and robot mass cannot be
  established from the available footage or description.
- The video's metric route length has not been measured. The video's 2025 event
  is different from the supplied 2026-27 rulebook; exact equivalence is unverified.

## Implications for our robot

For our own reconstructed 6.755 m sample route, 67 mm wheels at a sustained
60 loaded RPM yield 0.21049 m/s and a straight-only lower bound of 32.09 s.
An 18.011 s run on that route would need at least 106.91 loaded RPM even with
zero turning or acceleration overhead. This calculation does not identify the
video robot's motor speed.

Our actual-run audit attributes roughly 28.2 s to probing and 26.3 s to turning.
Both the motion limits and replay overhead need attention; higher PID gains alone
cannot bridge the gap. Earlier faster probing failed reliability checks.

Next: measure loaded motor performance and power losses, improve learned-route
execution while retaining mismatch detection, and validate altered mazes. The
current simulation remains a completion baseline, not competition readiness or
a prediction of physical performance.

Original source footage, stream metadata and storyboard downloads are local
inspection caches excluded from Git. The report retains the source link and
selected visual evidence. No controller, firmware, wiring, or runtime
configuration was changed during this comparison.
