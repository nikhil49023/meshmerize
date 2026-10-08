# Gazebo match measurements

Result: **fail** — simulation deadline

| Measurement | Value |
|---|---|
| Dry time | 0.978 s |
| Actual time | 0.0 s |
| Match time | 0.978 / 330 s |
| Learned route | 0.0 m |
| Learned nodes | 1 |
| Restarts | 0 |
| Independent score estimate | 0.0 |
| Independent shortest-path estimate | False |
| Wall time including startup/shutdown | 6.616 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 1981 | 994.48 | 0.005 |
| `/odom` | 199 | 100.00 | 0.012 |
| `/imu/data` | 199 | 100.00 | 0.013 |
| `/model/meshmerize_bot/odometry` | 199 | 100.00 | 0.013 |
| `/meshmerize_bot/downward_camera` | 100 | 49.90 | 0.030 |
| `/cmd_vel` | 111 | 55.53 | 0.100 |
| `/meshmerize/reflectance` | 75 | 50.07 | 0.030 |
| `/meshmerize/status` | 8 | 4.70 | 0.221 |
| `/meshmerize/score` | 3 | 2.00 | 0.502 |
| `/meshmerize/finish_led` | 76 | 50.37 | 0.024 |

Rates describe this observer's delivered samples, not every publisher sample.

## Evidence checks

- PASS: `dry_start_accepted`
- FAIL: `dry_finish_observed`
- FAIL: `handler_replaced_at_start`
- FAIL: `actual_start_accepted`
- FAIL: `both_phases_completed`
- FAIL: `zero_final_command`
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
