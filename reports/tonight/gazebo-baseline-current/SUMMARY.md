# Gazebo match measurements

Result: **pass** — COMPLETED

| Measurement | Value |
|---|---|
| Dry time | 181.998 s |
| Actual time | 99.15900000000002 s |
| Match time | 282.238 / 330 s |
| Learned route | 6.860390402501569 m |
| Learned nodes | 28 |
| Restarts | 0 |
| Independent score estimate | 133.48 |
| Independent shortest-path estimate | False |
| Wall time including startup/shutdown | 288.990 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 282974 | 996.31 | 0.233 |
| `/odom` | 28371 | 99.89 | 0.233 |
| `/imu/data` | 28371 | 99.89 | 0.234 |
| `/model/meshmerize_bot/odometry` | 28371 | 99.89 | 0.234 |
| `/meshmerize_bot/downward_camera` | 14172 | 49.90 | 0.243 |
| `/cmd_vel` | 14274 | 50.27 | 0.233 |
| `/meshmerize/reflectance` | 14176 | 49.99 | 0.242 |
| `/meshmerize/status` | 1311 | 4.62 | 0.233 |
| `/meshmerize/score` | 568 | 2.00 | 0.512 |
| `/meshmerize/finish_led` | 14176 | 49.97 | 0.233 |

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
