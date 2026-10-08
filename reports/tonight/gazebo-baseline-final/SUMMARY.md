# Gazebo match measurements

Result: **pass** — COMPLETED

| Measurement | Value |
|---|---|
| Dry time | 181.879 s |
| Actual time | 98.87799999999999 s |
| Match time | 281.899 / 330 s |
| Learned route | 6.854984953244761 m |
| Learned nodes | 28 |
| Restarts | 0 |
| Independent score estimate | 133.54000000000002 |
| Independent shortest-path estimate | False |
| Wall time including startup/shutdown | 288.576 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 282801 | 996.75 | 0.228 |
| `/odom` | 28340 | 99.88 | 0.228 |
| `/imu/data` | 28340 | 99.88 | 0.229 |
| `/model/meshmerize_bot/odometry` | 28341 | 99.89 | 0.229 |
| `/meshmerize_bot/downward_camera` | 14159 | 49.90 | 0.240 |
| `/cmd_vel` | 14270 | 50.30 | 0.228 |
| `/meshmerize/reflectance` | 14158 | 49.99 | 0.239 |
| `/meshmerize/status` | 1310 | 4.62 | 0.242 |
| `/meshmerize/score` | 567 | 2.00 | 0.523 |
| `/meshmerize/finish_led` | 14159 | 49.97 | 0.228 |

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
