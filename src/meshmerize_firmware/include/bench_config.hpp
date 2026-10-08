#pragma once
#include <array>
#include <cstdint>

// A separate bench pin map for a raw L298 EN/IN1/IN2 interface.
// Never use this wiring with the competition firmware's DIR/PWM pin map.
namespace bench_config {
constexpr bool MOTOR_WIRING_VERIFIED = false;
constexpr bool SENSOR_VOLTAGES_VERIFIED = false;
constexpr std::array<int, 6> SENSOR_PINS{{36, 39, 34, 35, 32, 33}};
constexpr int LEFT_ENABLE = 25, LEFT_IN1 = 18, LEFT_IN2 = 19;
constexpr int RIGHT_ENABLE = 26, RIGHT_IN1 = 23, RIGHT_IN2 = 27;
constexpr int STOP_BUTTON = 13; // normally-open button to common GND
constexpr int PWM_HZ = 20000, PWM_BITS = 10;
constexpr float MAX_DUTY = 0.30f; // increase only after lab characterization
constexpr uint32_t MAX_BURST_MS = 3000, LINK_TIMEOUT_MS = 750;
constexpr uint32_t ARM_TIMEOUT_MS = 5000, SAMPLE_MS = 100;
}
