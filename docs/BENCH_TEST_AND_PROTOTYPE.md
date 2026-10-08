# Tonight’s work and tomorrow’s lab bring-up

The software experiments use the existing CAD robot. Its 49.79 mm wheels are
different from your reported **67 mm diameter × 20 mm wide** physical wheels.
No motor voltage, current, torque or loaded RPM has been measured yet. Hardware
limits must not be inferred from a successful Gazebo run.

Tonight’s results are in [the baseline report](../reports/tonight/baseline/BASELINE.md)
and [controlled experiments](../reports/tonight/experiments-release/EXPERIMENTS.md).
The default mission profile is unchanged. A separate `tonight_candidate.yaml`
now changes only turn gain. It retains probing speed, nominal speeds, the
wheel-speed cap, the 300 ms braking pause and finish confirmation.

## Commands for tonight

Run from `/mnt/faststorage/MAZE`:

```bash
./scripts/build_workspace.sh
source scripts/ros_environment.sh
source_workspace_overlay

ros2 run meshmerize_simulation analyze_match.py \
  reports/matches/harness-full-20261008-01 --output-dir reports/tonight/baseline

# Choose fresh output directories for additional experiments and matches.
ros2 run meshmerize_simulation benchmark_controller.py \
  --seeds 5 --output-dir reports/tonight/experiments-new

./scripts/run_match.sh --params-file \
  src/meshmerize_bringup/config/tonight_candidate.yaml \
  --output-dir reports/tonight/gazebo-new

pio run -d src/meshmerize_firmware -e bench_esp32dev
ros2 run meshmerize_simulation generate_height_gauges.py
ros2 run meshmerize_simulation render_prototype_layout.py
```

The benchmark runs four variants on the same training topology with five seeds:
ideal sensing plus explicit noise, motor-response and motor-imbalance assumptions.
Twenty runs are **not twenty different mazes**. The oracle never enters navigation.
Check completion, independent route distance and tracking before comparing times.
The early 0.82/4.0 candidate passed the initial planar tests but failed Gazebo contact
runs (replay mismatch and turn timeout). Stronger arming checks also expose failures
in two seeded fast-probe cases. The current candidate therefore retains the 0.65
probe ratio and tests only turn gain 4.0. Archived inputs retain the earlier
settings and failures. Junction arming now requires centered
tracking with aligned heading; known long edges also reject immediate old-junction
recrosses while clearing. Replay telemetry reports expected/observed ports and
distances without weakening the original mismatch checks.
The offline vertex audit distinguishes nominal route topology from the simulator's
provisional 5% driven-distance scoring tolerance. That tolerance is not specified
by the supplied rulebook; the diagnostic does not silently change score credit.

## Bench circuit: proposed routing, verification pending

[Standalone wiring diagram](bench_wiring.svg).

```mermaid
flowchart LR
  USB[USB supply] --> ESP[Original ESP32 Devkit]
  LOGIC[Verified regulated 5 V] --> IR[RLS-06]
  LOGIC --> L[Verified L298 logic supply]
  MOTOR[Current-limited rated motor supply] --> L
  ESP -->|ENA, ENB and four IN signals| L
  L --> ML[Left motor]
  L --> MR[Right motor]
  IR -->|Six analogue outputs| C[Six measured conditioning channels]
  C -->|ADC1 pins| ESP
  STOP[STOP button to GND] --> ESP
  G[Common ground] --- ESP
  G --- IR
  G --- L
```

| Bench connection | ESP32 GPIO |
|---|---:|
| L298 ENA / left PWM | 25 |
| L298 IN1 / IN2 | 18 / 19 |
| L298 ENB / right PWM | 26 |
| L298 IN3 / IN4 | 23 / 27 |
| Conditioned sensor analogue outputs, left to right | 36, 39, 34, 35, 32, 33 |
| Normally-open STOP button to common GND | 13 |

This map is **bench-only**. GPIO19/23/27 have different roles in the mission
firmware. Do not interchange firmware without rewiring and checking its pin map.
The raw L298 has EN plus two direction inputs per channel; the existing mission
adapter uses a different DIR/PWM interface. This diagnostic target implements
the actual EN/IN1/IN2 interface. [L298 pin functions and switching table](https://www.st.com/resource/en/datasheet/l298.pdf)

Remove ENA/ENB always-enabled jumpers before attaching PWM controls. Fit external
pull-downs, for example 10 kΩ, from each enable to common ground so the driver
remains disabled through ESP32 boot/reset. Confirm the exact ZX-040 board labels,
flyback protection and regulator arrangement in the lab. Its 5 V terminal may be
an input or regulator output depending on jumpers: do not connect an external
5 V supply until that is established. Initially power the ESP32 through USB only;
share ground with the independently verified motor/logic supplies. Do not join
multiple positive supply outputs. Keep motor-current wiring off the breadboard.

The RLS-06 requires 4.5–5 V. Start near a 3 mm emitter-to-track distance and test
2–6 mm. Measure its analogue output range on black/white before attaching ESP32
ADC pins. [Manufacturer manual](https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf)
An initial conditioning trial is **10 kΩ series from each output and 10 kΩ from
the ADC node to GND**, reducing a measured 5 V output to approximately 2.5 V.
Measure the conditioned range and loading effect; then add filtering if needed
and check settling time. ADC attenuation does not make GPIOs 5 V tolerant.
ESP32-reported ADC millivolts are estimates, not substitutes for the multimeter.
[Espressif ADC API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html)

## Lab sequence

1. Identify motor model/rated voltage and battery chemistry; do not assume that
   “60 RPM” establishes either voltage or loaded performance. Check continuity
   and the unpowered wiring against the diagram. Put the robot on a stand.
2. Verify the logic rails and driver configuration using the multimeter. Measure
   sensor outputs first with motors disconnected. Only then enable the sensor
   sampling gate and connect verified conditioning channels.
3. Set the bench supply within the identified motor rating, using an appropriate
   current limit from the part specification. Test one motor first, with the
   wheels lifted. Record terminal voltage, RPM and current at bounded PWM duties.
   Do not hold an unknown gearbox stalled to measure torque/current.
4. Match two motors and repeat with both starting. Measure driver voltage loss,
   minimum supply voltage and ESP32 resets. Startup peak current needs a scope,
   current probe or capable supply logging; a slow DMM cannot establish its peak.
5. Compare the battery holder under this load only after identifying its cells.
   Select the battery/regulator/driver from measured voltage and current needs.
   A long no-load motor test does not validate the battery for a rolling robot.
6. Measure component footprints, shaft shape, wheel track and sensor pitch; fit
   the adjustable base. Measure loaded motion, braking and ten repeat turns per
   direction before choosing final chassis dimensions or PID/speed gains.

Copy the blank templates from `src/meshmerize_firmware/tools/` to a new directory
under `reports/bench/`. Record instrument, load and supply conditions with every
measurement. Unknown fields stay blank/null; the template contains no fabricated
voltage, torque, current or RPM measurements.

## Diagnostic firmware and serial capture

The separate `bench_esp32dev` target needs neither encoders nor an IMU. Both
verification flags in `include/bench_config.hpp` are false. Motors coast at zero
output, with a physical STOP input, a 750 ms host-link deadline, a maximum 3 s
burst and a 30% duty cap. Bounds and rollover are covered by host tests.
No navigation or autonomous line following runs in this target.

After physically verifying the motor circuit, set `MOTOR_WIRING_VERIFIED=true`.
After checking and conditioning all sensor voltages, independently set
`SENSOR_VOLTAGES_VERIFIED=true`. Rebuild after changes. A verified motor circuit
does not imply the sensors are verified. Increase duty only after lab checks.

```bash
# TOMORROW, after verification; replace the USB device with the actual port.
pio run -d src/meshmerize_firmware -e bench_esp32dev \
  -t upload --upload-port /dev/ttyUSB0

# Passive logging: no motor request.
python3 src/meshmerize_firmware/tools/capture_bench.py \
  --port /dev/ttyUSB0 --seconds 10

# Explicit single-motor test, on a stand with a verified rated supply.
python3 src/meshmerize_firmware/tools/capture_bench.py \
  --port /dev/ttyUSB0 --motor L --duty .20 --duration-ms 1000
```

Use `--motor R` for the other motor and `--motor B` for both. Negative duty
tests reverse direction. Each invocation sends STOP first, checks INFO and ARM,
maintains PING and sends STOP on exit. Active reversal is rejected. Bursts stop
and disarm on expiry; new bursts require ARM again. Close other serial monitors
before logging. A disconnect still triggers the firmware link deadline.

Firmware serial commands are `INFO`, `PING`, `ARM`, `STOP`, and
`MOTOR L|R|B signed_duty duration_ms`. Keep PING arriving every 200 ms while
armed. Invalid/overlong commands stop outputs. Logging saves raw serial text,
JSONL, CSV and a manifest. RPM, current, torque and supply sag require external
measurements; they are not inferred from PWM or ADC values.

## Mechanical trials and time targets

See [prototype CAD instructions](../src/meshmerize_description/models/hardware_prototype/README.md)
and [layout drawing](../reports/tonight/prototype/layout.svg). Only the wheel
dimensions are user-reported; the remaining layout dimensions are illustrative.
Keep the rubber wheels. Print the 2–6 mm height blocks now, measure their actual
heights tomorrow, and defer fitted motor/sensor mounts until component dimensions
are known. The blocks are reference pieces, not calibrated gauges.

For the reconstructed sample maze, provisional targets are 120–150 s dry and
60–75 s actual with ten consecutive successes. They are neither published winning
times nor predictions for the unknown event maze. At 60 loaded RPM with 67 mm
wheels, `v = π × 0.067 × 60 / 60 = 0.21049 m/s`. The sample oracle's 6.755 m
route needs at least 32.1 s of straight travel alone. Turns, acceleration, probing
and braking add time; lower measured loaded RPM raises the bound.

| Sustained loaded RPM, assuming 67 mm diameter | Straight speed | 6.755 m straight-only time |
|---|---:|---:|
| 60 | 0.210 m/s | 32.1 s |
| 45 | 0.158 m/s | 42.8 s |
| 30 | 0.105 m/s | 64.2 s |

These are conditional calculations, not motor measurements. For an in-place
90° turn the ideal constant-speed time is `π × wheel_track / (4 × wheel_speed)`.
At the illustrative 130 mm track and 60 loaded RPM it is 0.485 s, before
acceleration, braking, slip and reacquisition. Measure these additions on the rig.

Under the supplied scoring formula, four checkpoints, both completions, shortest
actual path, LED and no penalties give `score = 495 − dry_s − actual_s`.
150/75 s yields 270; 120/60 s yields 315. Actual time credit requires the shortest
path. These are score examples, not a winning threshold.
[Supplied 2026–27 rulebook](reference/Meshemerize_Problem_Statement_compressed.pdf)
