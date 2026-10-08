# Gazebo match measurements

Result: **fail** — module 'rosbag2_py' has no attribute 'QoS'

| Measurement | Value |
|---|---|
| Dry time | None s |
| Actual time | None s |
| Match time | None / 330 s |
| Learned route | None m |
| Learned nodes | None |
| Restarts | None |
| Independent score estimate | None |
| Independent shortest-path estimate | None |
| Wall time including startup/shutdown | 0.166 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|

Rates describe this observer's delivered samples, not every publisher sample.

## Evidence checks

- PASS: `clean_shutdown`

CAD/contact and sensor simulation uses provisional motor, support, mass and traction values.
ESP32 electronics, ADC quantization, battery sag and a physical motor-driver circuit are not emulated.
The independent score is a simulator estimate. Physical/event validation remains necessary.

See `mission_results.json`, `telemetry.csv`, `ground_truth.csv`, `status.jsonl`, `score.jsonl`,
`events.jsonl`, `launch.log`, `ros_logs/`, `session/`, `inputs/` and `bag/`.
