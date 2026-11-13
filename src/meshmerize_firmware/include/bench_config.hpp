#pragma once
#include <array>
#include <cstdint>

// Pin mapping matching the physical robot wiring:
// L298N driver, 6-channel IR sensor, dual LDRs, and wheel encoders.
namespace bench_config {
constexpr bool MOTOR_WIRING_VERIFIED = true;
constexpr bool SENSOR_VOLTAGES_VERIFIED = true;

// Six-channel IR line sensor (GPIO 32, 33, 25, 26, 27, 14)
constexpr std::array<int, 6> SENSOR_PINS{{32, 33, 25, 26, 27, 14}};

// L298N Motor Driver
// Left motor (OUT1/OUT2)
constexpr int LEFT_ENABLE = 23;  // ENA
constexpr int LEFT_IN1 = 18;     // IN1
constexpr int LEFT_IN2 = 19;     // IN2

// Right motor (OUT3/OUT4)
constexpr int RIGHT_ENABLE = 22; // ENB
constexpr int RIGHT_IN1 = 21;    // IN3
constexpr int RIGHT_IN2 = 5;     // IN4

// Wheel encoders (single channel interrupts)
constexpr int LEFT_ENC = 34;
constexpr int RIGHT_ENC = 35;

// Light Dependent Resistors (LDR) digital comparator inputs
constexpr int LEFT_LDR = 16;
constexpr int RIGHT_LDR = 17;

// Buttons & LED (unconnected in current circuit: "without led and button")
constexpr int STOP_BUTTON = -1; // Disabled: user circuit has no button connected
constexpr int CAL_BUTTON = -1;  // Disabled (GPIO 14 is dedicated to line sensor 6)
constexpr int LED_PIN = 4;      // GPIO 4 (unconnected)

// IMU / I2C (no IMU connected; pins 16 & 17 dedicated to LDRs)
constexpr int IMU_SDA = -1;
constexpr int IMU_SCL = -1;
constexpr int IMU_ADDRESS = 0x68;

// PWM configuration
constexpr int PWM_HZ = 1000, PWM_BITS = 10;
constexpr float MAX_DUTY = 1.00f; // Allow up to 100% duty for 6V battery on L298N
constexpr uint32_t MAX_BURST_MS = 15000, LINK_TIMEOUT_MS = 750;
constexpr uint32_t ARM_TIMEOUT_MS = 5000, SAMPLE_MS = 100;
}
