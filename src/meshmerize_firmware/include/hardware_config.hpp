#pragma once
#include <array>
// EXAMPLE wiring for the ORIGINAL ESP32 Dev Module (not an ESP32-S3 camera
// board). Verify against your driver, sensor board and electrical schematics.
namespace hardware {
constexpr std::array<int,6> SENSOR_PINS{{36,39,34,35,32,33}}; // ADC1, left to right
constexpr int LEFT_PWM=25, RIGHT_PWM=26, LEFT_DIR=18, RIGHT_DIR=19;
constexpr int LEFT_ENC_A=21, LEFT_ENC_B=22, RIGHT_ENC_A=23, RIGHT_ENC_B=27;
constexpr int START_PIN=13, CALIBRATE_PIN=14, RED_LED_PIN=4; // buttons to GND
constexpr bool USE_IMU=true; // strongly recommended for pivot/loop accuracy
constexpr int IMU_SDA=16, IMU_SCL=17, IMU_ADDRESS=0x68, IMU_YAW_SIGN=1;
constexpr bool LEFT_FORWARD_HIGH=true, RIGHT_FORWARD_HIGH=true;
constexpr int LEFT_ENCODER_SIGN=1, RIGHT_ENCODER_SIGN=1;
constexpr bool WHITE_HIGH=false; // RLS-06 analogue output polarity: measure it!
constexpr bool WIRING_VERIFIED=false;
constexpr double ENCODER_TICKS_PER_REV=0; // measured QUADRATURE counts/wheel rev
constexpr double WHEEL_RADIUS=.0248950207067, WHEEL_SEPARATION=.1534; // CAD
constexpr double MAX_WHEEL_SPEED=.15642; // assumed 60 rpm; measure under load
constexpr double WHEEL_KP=1.5, WHEEL_KI=1.0; // PWM duty/(m/s); tune on stands
constexpr int PWM_HZ=20000, PWM_BITS=10;
constexpr uint32_t CONTROL_US=20000, TELEMETRY_MS=500;
constexpr uint32_t LONG_PRESS_MS=2000, DEBOUNCE_MS=30;
constexpr double CALIBRATION_SECONDS=10;
static_assert(LEFT_ENCODER_SIGN==1 || LEFT_ENCODER_SIGN==-1);
static_assert(RIGHT_ENCODER_SIGN==1 || RIGHT_ENCODER_SIGN==-1);
static_assert(IMU_YAW_SIGN==1 || IMU_YAW_SIGN==-1);
}
