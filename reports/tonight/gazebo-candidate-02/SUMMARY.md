# Gazebo match measurements

Result: **fail** — FAULT

| Measurement | Value |
|---|---|
| Dry time | 71.479 s |
| Actual time | 0.0 s |
| Match time | 71.479 / 330 s |
| Learned route | 0.0 m |
| Learned nodes | 12 |
| Restarts | 0 |
| Independent score estimate | 50.0 |
| Independent shortest-path estimate | False |
| Wall time including startup/shutdown | 76.657 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 71718 | 993.10 | 0.075 |
| `/odom` | 7204 | 99.75 | 0.075 |
| `/imu/data` | 7204 | 99.75 | 0.075 |
| `/model/meshmerize_bot/odometry` | 7204 | 99.75 | 0.075 |
| `/meshmerize_bot/downward_camera` | 3595 | 49.79 | 0.084 |
| `/cmd_vel` | 3610 | 50.01 | 0.168 |
| `/meshmerize/reflectance` | 3587 | 49.91 | 0.111 |
| `/meshmerize/status` | 338 | 4.70 | 0.223 |
| `/meshmerize/score` | 144 | 2.00 | 0.513 |
| `/meshmerize/finish_led` | 3588 | 49.96 | 0.131 |

Rates describe this observer's delivered samples, not every publisher sample.

## Evidence checks

- PASS: `dry_start_accepted`
- FAIL: `dry_finish_observed`
- FAIL: `handler_replaced_at_start`
- FAIL: `actual_start_accepted`
- FAIL: `both_phases_completed`
- PASS: `zero_final_command`
- FAIL: `finish_led_on`
- FAIL: `ground_truth_inside_finish`
- PASS: `within_match_budget`
- FAIL: `within_actual_budget`
- PASS: `wheel_commands_within_limit`
- FAIL: `independent_referee_observed_finish`
- FAIL: `saved_route_exists`
- PASS: `clean_shutdown`

CAD/contact and sensor simulation uses provisional motor, support, mass and traction values.
ESP32 electronics, ADC quantization, battery sag and a physical motor-driver circuit are not emulated.
The independent score is a simulator estimate. Physical/event validation remains necessary.

See `mission_results.json`, `telemetry.csv`, `ground_truth.csv`, `status.jsonl`, `score.jsonl`,
`events.jsonl`, `launch.log`, `ros_logs/`, `session/`, `inputs/` and `bag/`.
