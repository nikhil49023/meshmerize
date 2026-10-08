# Gazebo match measurements

Result: **pass** — COMPLETED

| Measurement | Value |
|---|---|
| Dry time | 6.396000000000001 s |
| Actual time | 5.677 s |
| Match time | 13.076 / 330 s |
| Learned route | 0.6170230000010991 m |
| Learned nodes | 2 |
| Restarts | 0 |
| Independent score estimate | 383.571 |
| Independent shortest-path estimate | True |
| Wall time including startup/shutdown | 20.180 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 14778 | 976.86 | 0.295 |
| `/odom` | 1493 | 98.76 | 0.298 |
| `/imu/data` | 1494 | 98.76 | 0.298 |
| `/model/meshmerize_bot/odometry` | 1493 | 98.76 | 0.298 |
| `/meshmerize_bot/downward_camera` | 742 | 49.00 | 0.312 |
| `/cmd_vel` | 853 | 56.35 | 0.296 |
| `/meshmerize/reflectance` | 728 | 49.66 | 0.311 |
| `/meshmerize/status` | 70 | 4.76 | 0.295 |
| `/meshmerize/score` | 30 | 2.00 | 0.698 |
| `/meshmerize/finish_led` | 729 | 49.72 | 0.297 |

Rates describe this observer's delivered samples, not every publisher sample.

## Evidence checks

- PASS: `dry_start_accepted`
- PASS: `dry_finish_observed`
- PASS: `handler_replaced_at_start`
- PASS: `actual_start_accepted`
- PASS: `both_phases_completed`
- PASS: `zero_final_command`
- PASS: `finish_led_on`
- PASS: `ground_truth_inside_finish`
- PASS: `within_match_budget`
- PASS: `within_actual_budget`
- PASS: `wheel_commands_within_limit`
- PASS: `independent_referee_observed_finish`
- PASS: `saved_route_exists`
- PASS: `clean_shutdown`

CAD/contact and sensor simulation uses provisional motor, support, mass and traction values.
ESP32 electronics, ADC quantization, battery sag and a physical motor-driver circuit are not emulated.
The independent score is a simulator estimate. Physical/event validation remains necessary.

See `mission_results.json`, `telemetry.csv`, `ground_truth.csv`, `status.jsonl`, `score.jsonl`,
`events.jsonl`, `launch.log`, `ros_logs/`, `session/`, `inputs/` and `bag/`.

![Measured trajectory and match timing](match.png)
