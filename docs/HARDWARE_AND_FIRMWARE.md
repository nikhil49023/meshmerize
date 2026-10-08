# Hardware and ESP32 firmware

This document describes the physical prototype, the two existing ESP32 targets,
and the measurements needed to commission them. The motors and wheel encoders
are available according to the team; their electrical characteristics and
operation have not been verified by this project. **No physical hardware has
been powered or flashed by the agent. Competition readiness remains unknown.**

The practical short-term choice is to retain the available 60 RPM geared motors
and rubber wheels, characterize them, and complete reliable navigation before
changing motors. An encoder-equipped motor is useful only after its output
signals, counts and direction have been checked. Simulation and successful
compilation do not establish those physical facts.

## Component inventory and evidence

| Component | Available information | Measurement or work still required |
|---|---|---|
| Two geared DC motors | Team reports 60 RPM motors with mounted gears and wheel encoders | Model, rated voltage, encoder type, counts, current, loaded speed and gearbox backlash |
| Two existing rubber wheels | Team reports 67 mm diameter and 20 mm tread width | Loaded rolling circumference, shaft fit, runout and traction |
| Original ESP32 Devkit | Firmware targets `esp32dev`, not an ESP32-S3 camera board | Confirm actual module, exposed pins and supply arrangement |
| SmartElex RLS-06 | Six IR line-sensing channels; firmware uses six analogue signals | Board/output identification, polarity, voltage range, emitter pitch, height and contrast |
| L298 ZX-040 board | Raw two-bridge motor driver | Board labels, enable jumpers, regulator arrangement, flyback protection, voltage loss and heating |
| Four-AAA holder | Holder is available; cells are unspecified | Chemistry, fresh/loaded voltage, startup sag and usable capacity |
| 3D printer | Available for prototype parts | Actual component fit, print tolerances and mount stiffness |
| Heading IMU | Firmware supports an MPU6050-compatible gyro; availability is unconfirmed | Obtain and verify it, or validate encoder-only heading |
| Buttons, red LED, wiring and regulated rails | Required by the implementation; complete fitted assembly is unverified | Procurement/assembly, pin and power verification |

The [measurement template](../src/meshmerize_firmware/tools/measurement_template.json)
keeps reported dimensions separate from measurements. Record instrument, supply,
load, date and test conditions alongside every result; unknown fields remain
null. Blank worksheets are available for
[motors](../src/meshmerize_firmware/tools/motor_measurements.csv),
[sensors](../src/meshmerize_firmware/tools/sensor_measurements.csv) and
[rolling tests](../src/meshmerize_firmware/tools/rolling_measurements.csv).

## Reported geometry, CAD geometry and prototype assumptions

| Quantity | Current source | Status |
|---|---|---|
| Physical wheel diameter / tread width | 67 / 20 mm, team report | Not measured under load |
| Physical wheel radius | 33.5 mm derived from reported diameter | Candidate value, not a rolling calibration |
| Firmware wheel radius | 24.8950207067 mm | Reference CAD value; does not match the reported wheels |
| Firmware wheel separation | 153.4 mm | Reference CAD value; physical track unmeasured |
| Firmware wheel-speed cap | 0.15642 m/s | Provisional 60 RPM cap for the smaller CAD wheels |
| Shared-controller sensor offset | 110 mm | CAD/default configuration; physical offset unmeasured |
| Adjustable chassis study | 150 × 100 × 3 mm base, 130 mm track, 60 mm sensor offset | Illustrative layout dimensions, not fitted hardware |
| Robot mass, inertia and contact behaviour | Simulation assumptions | Not physically calibrated |

Use the measured centre-to-centre wheel track for differential odometry. Measure
sensor forward offset from the axle centreline to the emitter row, and sensor
height from the optical emitters to the track. Measure rolling circumference
under the actual robot load rather than assuming tyre diameter is exact.

For wheel diameter `D` in metres and sustained loaded wheel speed `n` in RPM:

```text
wheel_speed = pi * D * n / 60
distance_per_encoder_count = rolling_circumference / counts_per_wheel_revolution
ideal_90_degree_pivot_time = pi * wheel_track / (4 * wheel_speed)
```

At 67 mm and **60 loaded RPM**, wheel speed is 0.21049 m/s. The sample's
6.755 m shortest route requires 32.09 s of translation alone. With 16 in-place
quarter-turns and an illustrative 130 mm track, ideal pivot time adds 7.76 s.
Acceleration, braking, corrections, sensing and supply sag add further time.
These are conditional calculations, not measured completion times or a zonal
qualification threshold. See the [performance plan](PERFORMANCE_IMPROVEMENT_PLAN.md).

Keep the existing rubber tyres for the first physical prototype. The
[adjustable chassis source and fit instructions](../src/meshmerize_description/models/hardware_prototype/README.md)
and [layout drawing](../reports/tonight/prototype/layout.svg) provide a study,
not a final motor or sensor mount. The printable
[3 mm reference block](../reports/tonight/print_trials/sensor_height_3mm.stl)
and other 2–6 mm blocks help height trials; measure the actual prints before use.
Preserve the original imported CAD and print fitted mounts after measuring
shafts, gearbox clearance, sensor dimensions and the battery arrangement.

## Firmware targets and shared controller

| Target | Source | Purpose | Dependencies before motion |
|---|---|---|---|
| `esp32dev` | [`src/main.cpp`](../src/meshmerize_firmware/src/main.cpp) | Standalone dry exploration, learned-route actual replay and match handling | Compatible driver wiring, calibrated analogue sensors, verified wheel encoders, measured configuration and optional configured IMU |
| `bench_esp32dev` | [`src/bench_main.cpp`](../src/meshmerize_firmware/src/bench_main.cpp) | Bounded raw-L298 component tests and analogue logging | Independently verified motor and/or sensor circuits; no encoder or IMU required |

Both targets use the pinned `espressif32@7.0.1` PlatformIO platform, the
`esp32dev` board and C++17. The pinned Arduino target is described in the
[controller guide](CONTROLLER_AND_FIRMWARE.md). Their source filters select one
entry point at a time; they are separate programs and have different pin maps.
Build output stays under `build/meshmerize_firmware/pio` at workspace root.

The mission target includes the same portable
[controller header](../src/meshmerize_controller/include/meshmerize_controller/controller.hpp)
used by ROS through the native C API. The ESP32 runs without ROS, a laptop,
wireless control or an imported arena map. Its hardware adapter samples ADCs,
counts encoder transitions, estimates local odometry, runs wheel-speed PI
control, handles buttons/LED and stores calibration and a route snapshot in NVS.
The bench target uses its separate host-tested bounded-command policy and does
not execute navigation.

```mermaid
flowchart LR
  IR[Six conditioned analogue channels] --> CAL[Per-channel black/white calibration]
  CAL --> M[Shared mission controller]
  E[Wheel encoder A/B signals] --> O[Local wheel-distance odometry]
  I[Optional calibrated gyro] --> O
  O --> M
  M --> V[Bounded left/right wheel targets]
  V --> PI[Wheel-speed PI control]
  PI --> D[Verified motor-driver backend]
  M --> R[Dry graph / actual route]
  R --> M
  M --> L[Phase / red LED / diagnostics]
```

The mission loop defaults to 20 ms, or 50 Hz. It averages four ADC readings per
sensor each control iteration, uses 20 kHz / 10-bit motor PWM, and prints phase,
fault, graph size, timers, restarts and readiness every 500 ms. Wi-Fi and
Bluetooth are switched off. Late control computation, invalid inputs and failed
configured gyro reads stop navigation; the task watchdog also supervises the
program. The bench link timeout described below belongs to the bench target,
not to autonomous mission operation.

The mission's `configuration()` currently copies **only** wheel-speed cap and
wheel separation from `hardware_config.hpp` into the shared controller.
Navigation speeds, sensor offset, probe ratio and turn controls otherwise retain
header defaults. ROS YAML files, including `tonight_candidate.yaml`, are not
automatically applied to the ESP32 target. A measured physical mission profile
still needs explicit configuration wiring; editing wheel radius alone is
insufficient.

## Mission pin map: existing example, verification pending

The following table is the current
[`hardware_config.hpp`](../src/meshmerize_firmware/include/hardware_config.hpp)
example for an original ESP32 Devkit. It describes code assignments, not a
verified electrical schematic.

| Signal | GPIO / setting |
|---|---|
| Sensor analogue inputs, left to right | 36, 39, 34, 35, 32, 33; ADC1 |
| Left PWM / DIR | 25 / 18 |
| Right PWM / DIR | 26 / 19 |
| Left encoder A / B | 21 / 22 |
| Right encoder A / B | 23 / 27 |
| START button | 13, normally-open button to common GND |
| CALIBRATE button | 14, normally-open button to common GND |
| Red LED output | 4, with appropriate LED circuitry |
| Configured IMU SDA / SCL | 16 / 17 |
| Configured IMU address | `0x68` |

**The raw L298 mission backend remains unimplemented.** The existing mission
`motor()` routine supplies one DIR signal and one PWM signal per motor. A raw
L298 bridge uses EN plus two IN signals. Do not wire the two tables as if they
were interchangeable or assume successful compilation resolves this mismatch.

A mission L298 backend needs independent enable PWM, both direction inputs per
bridge, zero/fault output handling and disable-before-direction-change behaviour.
Its allocation must avoid sensors, encoders, IMU, buttons, serial and reserved
ESP32 pins. Confirm the actual module's boot-strapping and flash restrictions,
and verify reset/boot with outputs disabled. Active electrical braking is
separate from coasting and requires measured stopping distance, braking current
and driver limits before use.

## Bench pin map and bounded control

The current
[`bench_config.hpp`](../src/meshmerize_firmware/include/bench_config.hpp)
provides the raw EN/IN1/IN2 interface. The code supports this interface; the
physical wiring has not been verified.

| Bench connection | ESP32 GPIO |
|---|---|
| L298 ENA / left PWM | 25 |
| L298 IN1 / IN2 | 18 / 19 |
| L298 ENB / right PWM | 26 |
| L298 IN3 / IN4 | 23 / 27 |
| Conditioned sensor inputs, left to right | 36, 39, 34, 35, 32, 33 |
| STOP button to common GND | 13 |

GPIO19 is mission right DIR; GPIO23/27 are mission right encoder inputs.
Switching firmware therefore requires checking the wiring again. The bench
STOP button acts as STOP, while the mission assignment on GPIO13 is START.

Both bench verification flags initially remain false:

- `MOTOR_WIRING_VERIFIED` gates ARM and motor output.
- `SENSOR_VOLTAGES_VERIFIED` gates ADC sampling independently; samples contain
  null ADC fields while it is false.

The bench policy limits duty magnitude to 0.30 and each burst to at most 3000 ms.
It disarms after burst expiry, a 750 ms PING timeout, an idle ARM of 5000 ms,
invalid commands or a held STOP input. Zero duty disables the enables and
coasts; it is not an active brake. An active MOTOR command cannot be replaced
with a reversal. The host helper sends PING every 200 ms, checks the INFO
protocol and firmware limits, and sends STOP before and after capture.

Supported serial commands at 115200 baud are:

```text
INFO
PING
ARM
STOP
MOTOR L 0.20 1000
MOTOR R -0.20 1000
MOTOR B 0.20 1000
```

Each motor command requires ARM, and ARM requires verified motor wiring. The
commands shown are individual examples; continuous PING is required while
armed. Use the capture helper for bounded tests. RPM, current and torque are
not inferred from duty or ADC readings.

## Encoder and heading commissioning

The team's report establishes encoder availability, not compatibility. The
mission interrupt handler expects **two digital quadrature signals A and B per
wheel** and counts both edges of both channels. Determine whether the installed
encoders provide that interface. A single-channel tachometer or an analogue
signal cannot be connected as an equivalent configuration shortcut.

1. Identify encoder supply, output type and A/B voltage with the actual device
   specification and instruments. ESP32 GPIOs are not 5 V tolerant. Condition
   outputs or use suitable pull-ups where required by the encoder output type.
2. Observe A/B phase ordering and transitions while manually rotating the wheel.
   Count several complete **output-wheel** revolutions; account for gearbox
   ratio and x4 quadrature convention. Enter measured counts per wheel revolution
   in `ENCODER_TICKS_PER_REV`, not a motor-shaft pulse count from a catalogue.
3. Confirm each forward wheel produces positive distance. Set
   `LEFT_ENCODER_SIGN` and `RIGHT_ENCODER_SIGN` to `+1` or `-1` from that test.
   Separately verify motor forward polarity using `LEFT_FORWARD_HIGH` and
   `RIGHT_FORWARD_HIGH` against the actual driver backend.
4. Test forward, reverse, low speed and simultaneous motor starts. Check that
   counts remain reliable under electrical noise and that measured wheel speed
   agrees with a timed distance or independent tachometer reading.
5. The current firmware has one shared `ENCODER_TICKS_PER_REV` constant. If the
   two installed encoders have different measured counts, add verified per-wheel
   conversion rather than averaging incompatible counts.

`USE_IMU=true` requires a working configured gyro. The existing adapter uses the
MPU6050-compatible register interface at `0x68`, a 65.5 LSB/(degree/s) scale,
and a stationary approximately two-second bias calibration at boot. Verify
module voltage, address, mounting, positive yaw sign and drift. Failed reads
invalidate readiness and stop the controller. With the IMU enabled, yaw is
integrated from gyro rate; this is not a general sensor-fusion filter.

`USE_IMU=false` uses differential encoder heading:
`delta_yaw = (right_distance - left_distance) / wheel_track`. Encoders remain
mandatory. Accept this fallback only after repeated left/right pivots and loops
under the real load and tyres; wheel slip and backlash affect its accuracy.
Do not change `WIRING_VERIFIED` or insert fictional encoder counts merely to
bypass the readiness gate.

## Power and analogue sensor interface

Use the [proposed bench circuit](bench_wiring.svg) and detailed
[lab guide](BENCH_TEST_AND_PROTOTYPE.md) during verification. They are proposed
connections, not a tested schematic for this particular board.

Remove ENA/ENB always-enabled jumpers before supplying enable PWM. External
pull-downs, for example 10 kΩ from each enable to common GND, keep the raw driver
disabled through ESP32 boot/reset. Establish the ZX-040 board's regulator jumper
and 5 V terminal function before connecting external logic power. Initially
power the ESP32 by USB and use independently verified motor/logic supplies with
common ground. Do not join positive supply outputs; keep motor-current wiring
off the breadboard. Verify flyback components, local decoupling and polarity.

The L298 requires a verified logic supply and loses motor voltage in its bipolar
output bridge. Under the datasheet's 1 A test conditions the typical source and
sink drops sum to approximately 2.55 V; actual loss depends on current and
temperature. Measure motor-terminal voltage and board heating, not only battery
voltage. Four AAA cells do not establish a suitable supply: their chemistry,
startup sag and the board regulator arrangement are unknown. Choose battery
and regulated logic rails from measured requirements and motor ratings; do not
overvolt unknown-rated 60 RPM motors to chase speed.
[L298 datasheet](https://www.st.com/resource/en/datasheet/l298.pdf).

The RLS-06 manual specifies a 4.5–5 V supply and approximately 3 mm useful
working height, with trials up to 6 mm. Measure each analogue output on black
and white before connecting the ESP32. The lab guide proposes a first trial
of 10 kΩ series and 10 kΩ to GND per ADC input, halving a measured 5 V signal
to approximately 2.5 V. Check actual loading, range and settling before accepting
it. ADC attenuation does not make GPIOs 5 V tolerant, and reported ADC
millivolts are estimates rather than DMM measurements.
[RLS-06 manual](https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf),
[ESP32 ADC API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html).

Measure sensor emitter positions and test height, offset and contrast under the
track lighting. Firmware expects sensor order left to right and independently
calibrates each channel. The feature classifier uses the two centre channels
and the two outer channels to distinguish branches from ordinary tape. Confirm
that an ordinary 30 mm line does not illuminate every channel or falsely
indicate a side branch; a narrower array may require different placement or a
revised classifier. Test a straight, displaced straight, T, cross, dead end,
closely spaced junctions and finish pad before maze navigation.

The CAL button starts a ten-second black/white sweep before dry START, with
motors stopped. `WHITE_HIGH` must match measured polarity. Every channel needs
at least 100 raw ADC counts of black/white contrast for calibration validity;
that code threshold alone does not prove good sensing under motion. Calibration
is stored with a CRC in NVS. The route snapshot is saved after dry completion
for inspection; a reboot does not automatically restore a route or resume the
competition clock.

## Build and lab capture commands

Run these from workspace root. Compilation alone does not enable the physical
gates or make the mission L298 interface compatible.

```bash
cd /mnt/faststorage/MAZE
pio run -d src/meshmerize_firmware -e esp32dev -e bench_esp32dev
./scripts/check_controller.sh
python3 src/meshmerize_firmware/tools/capture_bench.py --help
```

The capture program requires `pyserial` in the Python environment. Choose the
actual device path and a fresh output directory for every capture. Close other
serial monitors before opening the port.

**Only after the circuit has been physically checked**, independently set the
appropriate bench verification flags, rebuild and flash the bench target:

```bash
pio run -d src/meshmerize_firmware -e bench_esp32dev
pio run -d src/meshmerize_firmware -e bench_esp32dev \
  -t upload --upload-port /dev/ttyUSB0
```

Passive capture requests no motor command. With the sensor gate false its ADC
columns remain blank; it still records protocol and policy state.

```bash
python3 src/meshmerize_firmware/tools/capture_bench.py \
  --port /dev/ttyUSB0 --seconds 10 \
  --output-dir reports/bench/passive-new
```

After motor verification, use a stand and a current-limited supply within the
identified rating for the first individual bursts:

```bash
python3 src/meshmerize_firmware/tools/capture_bench.py \
  --port /dev/ttyUSB0 --motor L --duty .20 --duration-ms 1000 \
  --output-dir reports/bench/left-stand-new

python3 src/meshmerize_firmware/tools/capture_bench.py \
  --port /dev/ttyUSB0 --motor R --duty .20 --duration-ms 1000 \
  --output-dir reports/bench/right-stand-new
```

Use `--motor B` only after the individual circuits and simultaneous-start supply
capacity are checked. Negative duty requests reverse direction. The initial
30% cap can be below motor stiction; failure to move at that duty does not
establish motor failure. Increase limits only after the motor, supply and driver
have been characterized. Do not hold an unknown gearbox stalled for a current
measurement. If available, `--supply-voltage` records a manually measured supply
voltage as metadata; it does not create a live voltage measurement.

Each capture saves `serial.txt`, `samples.jsonl`, `samples.csv` and
`manifest.json`. The CSV records host/device time, policy state, commanded duty
and available ADC readings. Startup peak current, RPM, battery sag, torque and
loaded travel need external instruments and worksheet entries. A slow DMM does
not establish startup peak current.

Mission upload is deferred until the driver backend, physical configuration and
feedback have been verified. The complete simulator can be exercised separately
with the [end-to-end harness commands](END_TO_END_SIMULATION.md); its camera,
odometry and contact model do not validate this circuit.

## First lab session and readiness gates

1. **Unpowered inspection:** identify motor, encoder and battery parts; measure
   footprints and shafts; check wiring, common ground and driver jumpers.
2. **Rails and sensors:** measure logic and sensor voltage/range with motors
   disconnected, verify conditioning, then test all six channels on representative
   tape features and 2–6 mm heights.
3. **Motor characterization:** bounded single-motor stand trials, then both
   motors starting. Record motor-terminal voltage, current, RPM, supply minima,
   resets and driver temperature. Verify encoder A/B signals in these conditions.
4. **Rolling geometry:** assemble the adjustable base and measure loaded
   circumference, track, sensor offset/height, mass, straight speed and braking.
   Match the two motors and verify forward/reverse odometry.
5. **Heading and wheel control:** characterize ten pivots in each direction,
   reacquisition, loop drift, wheel-speed feedforward/deadband and PI behaviour.
   Retain measured conservative speed/turn limits.
6. **Navigation:** test short edges, false junction recrosses, dead ends, loops,
   finish confirmation and full dry/replay matches on multiple layouts. Report
   failures as well as successful median/worst times.

The current mission readiness gate requires `WIRING_VERIFIED=true`, positive
encoder counts, valid per-channel calibration, calibration inactive and a ready
IMU when `USE_IMU=true`. Those checks are configuration/state gates; they do not
independently certify real encoder wiring, power capacity or physical route
correctness. A short START release begins the permitted phase, while a two-second
START hold requests restart. The mission button is not the bench's immediate
STOP command. Check power-off behaviour and the available physical stop method
during commissioning.

Remaining work before a physical competition attempt includes:

- Implement and test the raw-L298 mission backend and a verified complete pin
  allocation, or fit a compatible verified DIR/PWM driver.
- Characterize encoder voltage/type/counts/signs, gyro or encoder heading, and
  loaded motor/power performance.
- Apply measured wheel geometry, sensor offset and motion limits explicitly to
  the mission configuration; verify physical sensor feature classification.
- Fit stiff measured mounts, stable support and appropriate battery/logic power.
- Demonstrate repeatable complete dry and actual runs on altered mazes, including
  route correctness, restart behaviour and sensing/feedback failure handling.
- Check the finished assembly against the supplied rulebook: dimensions, onboard
  power, red finish LED, independent operation, calibration, code freeze and
  supervised restart requirements. Simulated completion is not this inspection.

The [controller guide](CONTROLLER_AND_FIRMWARE.md) describes shortest-path and
ambiguous dry-restart limitations. The
[implementation evidence](../reports/tonight/IMPLEMENTATION.md) records both
successful and failed software experiments. Keep that evidence separate from
new physical measurements and do not replace failures with a faster successful
sample when reporting reliability.
