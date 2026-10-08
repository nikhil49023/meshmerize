# Gazebo match measurements

Result: **fail** — FAULT

| Measurement | Value |
|---|---|
| Dry time | 169.219 s |
| Actual time | 31.80000000000001 s |
| Match time | 202.079 / 330 s |
| Learned route | 6.865888554801799 m |
| Learned nodes | 28 |
| Restarts | 0 |
| Independent score estimate | 141.01 |
| Independent shortest-path estimate | False |
| Wall time including startup/shutdown | 208.244 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 202490 | 997.20 | 0.234 |
| `/odom` | 20295 | 99.94 | 0.234 |
| `/imu/data` | 20295 | 99.94 | 0.234 |
| `/model/meshmerize_bot/odometry` | 20295 | 99.94 | 0.234 |
| `/meshmerize_bot/downward_camera` | 10133 | 49.89 | 0.243 |
| `/cmd_vel` | 10243 | 50.43 | 0.234 |
| `/meshmerize/reflectance` | 10152 | 49.99 | 0.242 |
| `/meshmerize/status` | 943 | 4.64 | 0.242 |
| `/meshmerize/score` | 406 | 2.00 | 0.514 |
| `/meshmerize/finish_led` | 10151 | 49.99 | 0.234 |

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
