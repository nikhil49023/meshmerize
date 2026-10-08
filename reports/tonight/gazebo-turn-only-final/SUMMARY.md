# Gazebo match measurements

Result: **pass** — COMPLETED

| Measurement | Value |
|---|---|
| Dry time | 177.119 s |
| Actual time | 96.138 s |
| Match time | 274.41900000000004 / 330 s |
| Learned route | 6.862893039641686 m |
| Learned nodes | 28 |
| Restarts | 0 |
| Independent score estimate | 138.132 |
| Independent shortest-path estimate | False |
| Wall time including startup/shutdown | 281.098 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 275501 | 997.10 | 0.230 |
| `/odom` | 27617 | 99.95 | 0.231 |
| `/imu/data` | 27617 | 99.95 | 0.231 |
| `/model/meshmerize_bot/odometry` | 27617 | 99.95 | 0.231 |
| `/meshmerize_bot/downward_camera` | 13788 | 49.90 | 0.240 |
| `/cmd_vel` | 13926 | 50.42 | 0.230 |
| `/meshmerize/reflectance` | 13797 | 49.99 | 0.239 |
| `/meshmerize/status` | 1276 | 4.62 | 0.252 |
| `/meshmerize/score` | 553 | 2.00 | 0.521 |
| `/meshmerize/finish_led` | 13800 | 50.00 | 0.231 |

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
