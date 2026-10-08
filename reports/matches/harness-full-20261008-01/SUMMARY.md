# Gazebo match measurements

Result: **pass** — COMPLETED

| Measurement | Value |
|---|---|
| Dry time | 181.83100000000002 s |
| Actual time | 98.87699999999998 s |
| Match time | 281.83099999999996 / 330 s |
| Learned route | 6.852997837746985 m |
| Learned nodes | 28 |
| Restarts | 0 |
| Independent score estimate | 135.0 |
| Independent shortest-path estimate | False |
| Wall time including startup/shutdown | 298.807 s |

## Delivered topic measurements

| Topic | Messages | Observed Hz | Maximum sim gap (s) |
|---|---:|---:|---:|
| `/clock` | 282373 | 994.93 | 0.346 |
| `/odom` | 28357 | 99.92 | 0.348 |
| `/imu/data` | 28358 | 99.92 | 0.348 |
| `/model/meshmerize_bot/odometry` | 28357 | 99.92 | 0.348 |
| `/meshmerize_bot/downward_camera` | 14160 | 49.89 | 0.362 |
| `/cmd_vel` | 14266 | 50.26 | 0.346 |
| `/meshmerize/reflectance` | 14163 | 49.92 | 0.361 |
| `/meshmerize/status` | 1310 | 4.62 | 0.500 |
| `/meshmerize/score` | 567 | 2.00 | 0.808 |
| `/meshmerize/finish_led` | 14163 | 49.92 | 0.346 |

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
