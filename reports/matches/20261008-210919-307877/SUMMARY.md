# Gazebo match measurements

Result: **fail** — FAULT

| Measurement | Value |
|---|---|
| Dry time | 176.738 s |
| Actual time | 32.018 s |
| Match time | 209.858 / 330 s |
| Learned route | 6.845305018491884 m |
| Learned nodes | 28 |
| Restarts | 0 |
| Independent score estimate | 133.542 |
| Independent shortest-path estimate | False |
| Wall time including startup/shutdown | 218.191 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 209910 | 995.53 | 0.285 |
| `/odom` | 21068 | 99.91 | 0.287 |
| `/imu/data` | 21068 | 99.91 | 0.287 |
| `/model/meshmerize_bot/odometry` | 21068 | 99.92 | 0.287 |
| `/meshmerize_bot/downward_camera` | 10526 | 49.92 | 0.300 |
| `/cmd_vel` | 10643 | 50.47 | 0.285 |
| `/meshmerize/reflectance` | 10538 | 49.98 | 0.299 |
| `/meshmerize/status` | 979 | 4.64 | 0.285 |
| `/meshmerize/score` | 421 | 2.00 | 0.627 |
| `/meshmerize/finish_led` | 10537 | 49.98 | 0.285 |

Rates describe this observer's delivered samples, not every publisher sample.

## Evidence checks

- PASS: `dry_start_accepted`
- PASS: `dry_finish_observed`
- PASS: `handler_replaced_at_start`
- PASS: `actual_start_accepted`
- FAIL: `both_phases_completed`
- PASS: `zero_final_command`
- FAIL: `finish_led_on`
- FAIL: `ground_truth_inside_finish`
- PASS: `within_match_budget`
- PASS: `within_actual_budget`
- PASS: `wheel_commands_within_limit`
- FAIL: `independent_referee_observed_finish`
- PASS: `saved_route_exists`
- PASS: `clean_shutdown`

CAD/contact and sensor simulation uses provisional motor, support, mass and traction values.
ESP32 electronics, ADC quantization, battery sag and a physical motor-driver circuit are not emulated.
The independent score is a simulator estimate. Physical/event validation remains necessary.

See `mission_results.json`, `telemetry.csv`, `ground_truth.csv`, `status.jsonl`, `score.jsonl`,
`events.jsonl`, `launch.log`, `ros_logs/`, `session/`, `inputs/` and `bag/`.
