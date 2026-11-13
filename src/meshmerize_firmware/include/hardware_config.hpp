#pragma once
#include <array>

// Master hardware configuration matching the physical robot wiring:
// L298N driver, 6-channel IR sensor, dual LDRs, and wheel encoders.
namespace hardware {
// Six-channel IR line sensor (GPIO 32, 33, 25, 26, 27, 14)
constexpr std::array<int,6> SENSOR_PINS{{32, 33, 25, 26, 27, 14}};

// L298N Motor Driver
// Left motor (OUT1/OUT2)
constexpr int LEFT_ENABLE = 23;  // ENA
constexpr int LEFT_IN1 = 18;     // IN1
constexpr int LEFT_IN2 = 19;     // IN2

// Right motor (OUT3/OUT4)
constexpr int RIGHT_ENABLE = 22; // ENB
constexpr int RIGHT_IN1 = 21;    // IN3
constexpr int RIGHT_IN2 = 5;     // IN4

// Single-channel wheel encoders
constexpr int LEFT_ENC = 34;
constexpr int RIGHT_ENC = 35;

// Light Dependent Resistors (LDR)
constexpr int LEFT_LDR = 16;
constexpr int RIGHT_LDR = 17;

// Buttons and LED
constexpr int START_PIN = 13;
constexpr int CALIBRATE_PIN = -1;
constexpr int RED_LED_PIN = 4;

// IMU / I2C (disabled when pins 16/17 are used for LDRs)
constexpr bool USE_IMU = false;
constexpr int IMU_SDA = -1, IMU_SCL = -1, IMU_ADDRESS = 0x68, IMU_YAW_SIGN = 1;

constexpr bool LEFT_FORWARD_HIGH = true, RIGHT_FORWARD_HIGH = true;
constexpr int LEFT_ENCODER_SIGN = 1, RIGHT_ENCODER_SIGN = 1;
constexpr bool WHITE_HIGH = false;
constexpr bool WIRING_VERIFIED = true;
constexpr double ENCODER_TICKS_PER_REV = 20; // 20-slot encoder disc
constexpr double WHEEL_RADIUS = .0335, WHEEL_SEPARATION = .1534; // 67mm physical wheels
constexpr double MAX_WHEEL_SPEED = .21049; // 60 rpm at 67mm diameter: 2*pi*r/60*60
constexpr double WHEEL_KP = 1.5, WHEEL_KI = 1.0;
constexpr int PWM_HZ = 1000, PWM_BITS = 10;
constexpr uint32_t CONTROL_US = 20000, TELEMETRY_MS = 500;
constexpr uint32_t LONG_PRESS_MS = 2000, DEBOUNCE_MS = 30;
constexpr double CALIBRATION_SECONDS = 10;
constexpr double DEFAULT_BLACK = 4000.0;
constexpr double DEFAULT_WHITE = 150.0;
constexpr double MIN_DUTY = 0.25;

static_assert(LEFT_ENCODER_SIGN == 1 || LEFT_ENCODER_SIGN == -1);
static_assert(RIGHT_ENCODER_SIGN == 1 || RIGHT_ENCODER_SIGN == -1);
static_assert(IMU_YAW_SIGN == 1 || IMU_YAW_SIGN == -1);
}
