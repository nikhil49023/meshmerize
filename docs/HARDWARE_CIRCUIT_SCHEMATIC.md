# Meshmerize Provisional Circuit Study

**10 October 2026 audit: this study is not a verified assembly wiring guide.**
Its L298 IN3/IN4 assignments on GPIO23/27 conflict with the current mission
encoder inputs; the mission backend supplies PWM/DIR rather than the raw L298's
enable/two-input interface. The proposed 6 V pack does not establish a regulated
5 V output from a 78M05-style regulator, and direct 9 V ESP32 VIN compatibility
has not been established for the actual board.

Use the [bench guide](BENCH_TEST_AND_PROTOTYPE.md) for proposed verification
connections and the [mission interface limitations](HARDWARE_AND_FIRMWARE.md)
for the current code. The original study below is retained as design history.
See the [preprint compatibility audit](../reports/chassis/2026-10-10/preprint_audit/AUDIT.md)
before assembling or powering the robot.

---

## 1. System Architecture & Power Routing

```mermaid
flowchart TD
    subgraph PowerSystem ["Power Distribution (Dual Isolated)"]
        B9V["HW 9V Battery (Logic)"]
        B4AAA["4x AAA Duracell Pack (6V Motor)"]
        SW_MOT["Motor Power Switch"]
    end

    subgraph Controller ["ESP32 Dev Module (30-Pin)"]
        ESP_VIN["VIN (Power In)"]
        ESP_3V3["3.3V Output Rail"]
        ESP_GND["Common GND"]
        ADC_PINS["ADC1: 36, 39, 34, 35, 32, 33"]
        I2C_PINS["I2C: SDA (16), SCL (17)"]
        MOTOR_PINS["Motor: 25, 18, 19 | 26, 23, 27"]
        UI_PINS["UI: START (13), CAL (14), LED (4)"]
    end

    subgraph Sensors ["Sensor Subsystems"]
        RLS["SmartElex RLS-06 (6-IR)"]
        DIVIDERS["6x 10k:10k Voltage Dividers"]
        MPU["MPU-6050 (6-Axis IMU)"]
    end

    subgraph Actuation ["Drive System"]
        L298["L298N Dual H-Bridge Driver"]
        MOT_L["Left BO Motor (67mm wheel)"]
        MOT_R["Right BO Motor (67mm wheel)"]
    end

    %% Power Connections
    B9V -->|"9V"| ESP_VIN
    B4AAA --> SW_MOT
    SW_MOT -->|"6V"| L298

    %% Logic Rails
    ESP_3V3 -->|"3.3V"| MPU
    ESP_VIN -->|"5V-9V to 5V Reg"| RLS

    %% Signal Connections
    RLS -->|"5V Analog (0-5V)"| DIVIDERS
    DIVIDERS -->|"Safe 0-2.5V"| ADC_PINS
    I2C_PINS <-->|"I2C 400kHz"| MPU
    MOTOR_PINS -->|"PWM & Direction"| L298
    L298 --> MOT_L
    L298 --> MOT_R

    %% Ground Bonding
    B9V --- ESP_GND
    B4AAA --- L298
    ESP_GND ===|"MANDATORY COMMON GND"| L298
    ESP_GND --- MPU
    ESP_GND --- RLS
    ESP_GND --- DIVIDERS
```

---

## 2. Complete ESP32 Pin Mapping Table

| ESP32 Pin | Label on Board | Connected To | Signal Description | Hardware Notes |
|---|---|---|---|---|
| **Pin 1** | `EN` | N/C | ESP32 Reset | Connected to onboard button |
| **Pin 2** | `VP / GPIO 36` | RLS-06 Sensor 1 (Far Left) | Analog Line Error | Via 10k:10k divider ($0\text{–}2.5\text{ V}$) |
| **Pin 3** | `VN / GPIO 39` | RLS-06 Sensor 2 (Mid Left) | Analog Line Error | Via 10k:10k divider ($0\text{–}2.5\text{ V}$) |
| **Pin 4** | `D34 / GPIO 34` | RLS-06 Sensor 3 (Center Left) | Analog Line Error | Via 10k:10k divider ($0\text{–}2.5\text{ V}$) |
| **Pin 5** | `D35 / GPIO 35` | RLS-06 Sensor 4 (Center Right) | Analog Line Error | Via 10k:10k divider ($0\text{–}2.5\text{ V}$) |
| **Pin 6** | `D32 / GPIO 32` | RLS-06 Sensor 5 (Mid Right) | Analog Line Error | Via 10k:10k divider ($0\text{–}2.5\text{ V}$) |
| **Pin 7** | `D33 / GPIO 33` | RLS-06 Sensor 6 (Far Right) | Analog Line Error | Via 10k:10k divider ($0\text{–}2.5\text{ V}$) |
| **Pin 8** | `D25 / GPIO 25` | L298N `ENA` | Left Motor Speed (PWM) | $10\text{ k}\Omega$ pull-down to GND |
| **Pin 9** | `D26 / GPIO 26` | L298N `ENB` | Right Motor Speed (PWM) | $10\text{ k}\Omega$ pull-down to GND |
| **Pin 10** | `D27 / GPIO 27` | L298N `IN4` | Right Motor Direction B | Logic level $3.3\text{ V}$ |
| **Pin 11** | `D14 / GPIO 14` | CALIBRATE Pushbutton | Black/White Calibration Trigger | Momentary switch to GND (`INPUT_PULLUP`) |
| **Pin 12** | `D12 / GPIO 12` | N/C | Unused (Boot strap safety) | Leave disconnected |
| **Pin 13** | `D13 / GPIO 13` | START Pushbutton | Mission Phase Trigger | Momentary switch to GND (`INPUT_PULLUP`) |
| **Pin 14** | `GND` | Common Ground Bus | System Reference (0V) | Common Ground for all components |
| **Pin 15** | `VIN` | HW 9V Battery (+) | Microcontroller Power In | Onboard AMS1117 steps 9V down to 3.3V |
| **Pin 16** | `D23 / GPIO 23` | L298N `IN3` | Right Motor Direction A | Logic level $3.3\text{ V}$ |
| **Pin 17** | `D22 / GPIO 22` | N/C | Free GPIO | Available |
| **Pin 18** | `TX0 / GPIO 1` | N/C (USB UART) | Serial Telemetry TX | Serial monitor |
| **Pin 19** | `RX0 / GPIO 3` | N/C (USB UART) | Serial Telemetry RX | Serial monitor |
| **Pin 20** | `D21 / GPIO 21` | N/C | Free GPIO | Available |
| **Pin 21** | `D19 / GPIO 19` | L298N `IN2` | Left Motor Direction B | Logic level $3.3\text{ V}$ |
| **Pin 22** | `D18 / GPIO 18` | L298N `IN1` | Left Motor Direction A | Logic level $3.3\text{ V}$ |
| **Pin 23** | `D5 / GPIO 5` | N/C | Free GPIO | Available |
| **Pin 24** | `TX2 / GPIO 17` | MPU-6050 `SCL` | I2C Clock (400 kHz) | $3.3\text{ V}$ I2C Bus |
| **Pin 25** | `RX2 / GPIO 16` | MPU-6050 `SDA` | I2C Data (400 kHz) | $3.3\text{ V}$ I2C Bus |
| **Pin 26** | `D4 / GPIO 4` | Red Finish LED | Finish State Indicator | Through $220\,\Omega$ resistor to Anode (+) |
| **Pin 27** | `D2 / GPIO 2` | N/C | Onboard LED | Leave disconnected |
| **Pin 28** | `D15 / GPIO 15` | N/C | Free GPIO | Available |
| **Pin 29** | `GND` | Common Ground Bus | Ground Reference | Tied to Pin 14 GND |
| **Pin 30** | `3V3` | MPU-6050 `VCC` | Clean 3.3V Logic Supply | Powers MPU-6050 |

---

## 3. Subsystem Wiring Schematics

### 3.1 Motor Driver (L298N Module)
```
          +-----------------------+
          |      L298N BOARD      |
          |                       |
[Left M+] | [OUT1]         [OUT3] | [Right M+]
[Left M-] | [OUT2]         [OUT4] | [Right M-]
          |                       |
          |  [12V]  [GND]   [5V]  |
          +----+------+------+----+
               |      |      |
4x AAA (+) ----+      |      +---- (Leave 5V JUMPER ON; 5V terminal can power RLS-06)
4x AAA (-) -----------+
                      |
ESP32 GND ------------+ (CRITICAL: COMMON GROUND BOND)

LOGIC HEADERS:
  ENA  <--- ESP32 GPIO 25 (Remove jumper! Add 10k pull-down to GND)
  IN1  <--- ESP32 GPIO 18
  IN2  <--- ESP32 GPIO 19
  IN3  <--- ESP32 GPIO 23
  IN4  <--- ESP32 GPIO 27
  ENB  <--- ESP32 GPIO 26 (Remove jumper! Add 10k pull-down to GND)
```

**Motor Logic Truth Table:**
* **Left Forward**: `IN1=HIGH`, `IN2=LOW`, `ENA=PWM`
* **Left Reverse**: `IN1=LOW`, `IN2=HIGH`, `ENA=PWM`
* **Right Forward**: `IN3=HIGH`, `IN4=LOW`, `ENB=PWM`
* **Right Reverse**: `IN3=LOW`, `IN4=HIGH`, `ENB=PWM`
* **Coast / Stop**: `ENA=0`, `ENB=0`

---

### 3.2 Sensor Array Voltage Dividers (SmartElex RLS-06)

The RLS-06 outputs $0\text{–}5\text{ V}$. ESP32 ADC1 pins accept max $3.3\text{ V}$. Six 2:1 resistor dividers step the signal down to a safe $0\text{–}2.5\text{ V}$:

```
RLS-06 Analog Out (0-5V) ----+
                             |
                           [10k Resistor]
                             |
                             +------> To ESP32 ADC1 Pin (Max 2.5V)
                             |
                           [10k Resistor]
                             |
Common GND ------------------+
```

Repeat this identical circuit for all 6 channels:
1. `OUT 1` $\rightarrow$ Divider $\rightarrow$ `GPIO 36`
2. `OUT 2` $\rightarrow$ Divider $\rightarrow$ `GPIO 39`
3. `OUT 3` $\rightarrow$ Divider $\rightarrow$ `GPIO 34`
4. `OUT 4` $\rightarrow$ Divider $\rightarrow$ `GPIO 35`
5. `OUT 5` $\rightarrow$ Divider $\rightarrow$ `GPIO 32`
6. `OUT 6` $\rightarrow$ Divider $\rightarrow$ `GPIO 33`

---

### 3.3 MPU-6050 (I2C Gyro/Accelerometer)

```
MPU-6050 Pin        ESP32 Pin
------------        ---------
VCC          -----> ESP32 3V3 (Pin 30)
GND          -----> Common GND
SCL          -----> GPIO 17 (Pin 24)
SDA          -----> GPIO 16 (Pin 25)
AD0          -----> GND (Sets I2C address to 0x68)
INT          -----> Not connected
```

---

### 3.4 Buttons and Indicator LED

```
START Button:
  One lead  -----> ESP32 GPIO 13
  Other lead-----> Common GND
  (Firmware activates internal INPUT_PULLUP)

CALIBRATE Button:
  One lead  -----> ESP32 GPIO 14
  Other lead-----> Common GND
  (Firmware activates internal INPUT_PULLUP)

Finish LED:
  ESP32 GPIO 4 -----> [220 Ohm Resistor] -----> Long Leg (Anode +)
                                                 Short Leg (Cathode -) -----> Common GND
```

---

## 4. Pre-Power Safety Checklist

1. [ ] **Common Ground Verified**: Multimeter continuity confirms ESP32 GND, L298N GND, Battery Negative, and Sensor GND are electrically 0 ohms.
2. [ ] **No Positive Rail Cross-Connections**: HW 9V (+) goes ONLY to ESP32 `VIN`. 4x AAA (+) goes ONLY to L298N `12V`.
3. [ ] **L298 Jumpers Removed**: ENA and ENB black shunt jumpers are removed; $10\text{ k}\Omega$ pull-down resistors are fitted to GND.
4. [ ] **Voltage Divider Sanity Check**: Apply 5V to divider input; measure $\approx 2.5\text{ V}$ at the ESP32 pin with a DMM before plugging in the ESP32.
5. [ ] **Stand Test**: Put robot on a stand so wheels do not touch the table during initial power-up.
