// Lab-only component characterization; no maze navigation, encoder or IMU needed.
// Motors and ADC sampling are independently disabled until checked in the lab.
#include <Arduino.h>
#include <WiFi.h>
#include <esp_task_wdt.h>
#include <cstdio>
#include <cstring>
#include "bench_config.hpp"
#include "bench_policy.hpp"

namespace cfg = bench_config;
namespace {
bench::Policy policy(cfg::MAX_DUTY, cfg::MAX_BURST_MS, cfg::LINK_TIMEOUT_MS, cfg::ARM_TIMEOUT_MS);
char command[80]{};
size_t used = 0;
bool discarding = false;
uint32_t last_sample = 0;

void write_pwm(int pin, int channel, float duty) {
  const uint32_t value = uint32_t(std::abs(duty) * ((1u << cfg::PWM_BITS) - 1));
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  (void)channel; ledcWrite(pin, value);
#else
  (void)pin; ledcWrite(channel, value);
#endif
}
void drive(bool left, float duty) {
  const int enable = left ? cfg::LEFT_ENABLE : cfg::RIGHT_ENABLE;
  const int in1 = left ? cfg::LEFT_IN1 : cfg::RIGHT_IN1;
  const int in2 = left ? cfg::LEFT_IN2 : cfg::RIGHT_IN2;
  const int channel = left ? 0 : 1;
  // Disable first, including when changing direction. Zero explicitly coasts.
  write_pwm(enable, channel, 0);
  digitalWrite(in1, duty > 0 ? HIGH : LOW);
  digitalWrite(in2, duty < 0 ? HIGH : LOW);
  write_pwm(enable, channel, duty);
}
void apply() {
  // Do not interrupt PWM on every loop iteration while the command is unchanged.
  static float previous_left = 2, previous_right = 2;
  if (policy.left != previous_left) { drive(true, policy.left); previous_left = policy.left; }
  if (policy.right != previous_right) { drive(false, policy.right); previous_right = policy.right; }
}
void reply(bool ok, const char* message) {
  Serial.printf("{\"kind\":\"reply\",\"ok\":%s,\"message\":\"%s\"}\n", ok ? "true" : "false", message);
}
void handle(uint32_t now) {
  if (!std::strcmp(command, "STOP")) { policy.stop(); reply(true, "stopped and disarmed"); }
  else if (!std::strcmp(command, "PING")) policy.ping(now);
  else if (!std::strcmp(command, "ARM")) {
    reply(policy.arm(cfg::MOTOR_WIRING_VERIFIED, now), "motor wiring verification gate");
  } else if (!std::strcmp(command, "INFO")) {
    Serial.printf("{\"kind\":\"info\",\"protocol\":\"meshmerize_bench_v1\",\"motor_verified\":%s,\"sensor_verified\":%s,"
                  "\"max_duty\":%.3f,\"max_burst_ms\":%u,\"link_timeout_ms\":%u}\n",
                  cfg::MOTOR_WIRING_VERIFIED ? "true" : "false",
                  cfg::SENSOR_VOLTAGES_VERIFIED ? "true" : "false",
                  cfg::MAX_DUTY, cfg::MAX_BURST_MS, cfg::LINK_TIMEOUT_MS);
  } else {
    char side = 0, trailing = 0; float duty = 0; unsigned duration = 0;
    if (std::sscanf(command, "MOTOR %c %f %u %c", &side, &duty, &duration, &trailing) == 3) {
      reply(policy.motor(side, duty, duration, now), "bounded motor burst");
    } else { policy.stop(); reply(false, "invalid command; stopped"); }
  }
  apply();
}
void sample(uint32_t now) {
  Serial.printf("{\"kind\":\"sample\",\"ms\":%u,\"armed\":%s,\"active\":%s,"
                "\"left_duty\":%.3f,\"right_duty\":%.3f,\"adc_raw\":",
                now, policy.armed ? "true" : "false", policy.active ? "true" : "false", policy.left, policy.right);
  if (!cfg::SENSOR_VOLTAGES_VERIFIED) { Serial.println("null,\"adc_mv\":null}"); return; }
  uint32_t raw[6]{}, millivolts[6]{};
  for (size_t i = 0; i < 6; ++i) {
    // Two separate ADC conversions; reported mV is an ADC estimate, not a DMM reading.
    raw[i] = analogRead(cfg::SENSOR_PINS[i]);
    millivolts[i] = analogReadMilliVolts(cfg::SENSOR_PINS[i]);
  }
  Serial.print('[');
  for (size_t i = 0; i < 6; ++i) Serial.printf("%s%u", i ? "," : "", raw[i]);
  Serial.print("],\"adc_mv\":[");
  for (size_t i = 0; i < 6; ++i) Serial.printf("%s%u", i ? "," : "", millivolts[i]);
  Serial.println("]}");
}
}

void setup() {
  // External pull-downs on ENA/ENB are needed while the ESP32 is booting.
  for (int pin : {cfg::LEFT_ENABLE, cfg::RIGHT_ENABLE, cfg::LEFT_IN1,
                  cfg::LEFT_IN2, cfg::RIGHT_IN1, cfg::RIGHT_IN2}) {
    pinMode(pin, OUTPUT); digitalWrite(pin, LOW);
  }
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(cfg::LEFT_ENABLE, cfg::PWM_HZ, cfg::PWM_BITS);
  ledcAttach(cfg::RIGHT_ENABLE, cfg::PWM_HZ, cfg::PWM_BITS);
#else
  ledcSetup(0, cfg::PWM_HZ, cfg::PWM_BITS); ledcSetup(1, cfg::PWM_HZ, cfg::PWM_BITS);
  ledcAttachPin(cfg::LEFT_ENABLE, 0); ledcAttachPin(cfg::RIGHT_ENABLE, 1);
#endif
  apply(); pinMode(cfg::STOP_BUTTON, INPUT_PULLUP);
  Serial.begin(115200); WiFi.mode(WIFI_OFF); btStop();
  analogReadResolution(12); analogSetAttenuation(ADC_11db);
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  esp_task_wdt_config_t watchdog{}; watchdog.timeout_ms = 1000; watchdog.trigger_panic = true;
  esp_task_wdt_init(&watchdog);
#else
  esp_task_wdt_init(1, true);
#endif
  esp_task_wdt_add(nullptr);
  reply(true, "bench ready; send INFO; outputs disabled until verified");
}

void loop() {
  const uint32_t now = millis();
  policy.tick(now);
  const bool stop_pressed = digitalRead(cfg::STOP_BUTTON) == LOW;
  if (stop_pressed) policy.stop();
  apply();
  // Bound serial processing so a stream of characters cannot starve STOP/watchdog.
  for (int budget = 0; budget < 80 && Serial.available(); ++budget) {
    const char c = char(Serial.read());
    if (c == '\r') continue;
    if (c == '\n') {
      command[used] = 0;
      if (!discarding && used) {
        if (stop_pressed) { policy.stop(); reply(false, "stop button held"); }
        else handle(now);
      }
      used = 0; discarding = false;
    } else if (!discarding) {
      if (used + 1 < sizeof(command)) command[used++] = c;
      else { policy.stop(); apply(); discarding = true; reply(false, "command too long; stopped"); }
    }
  }
  if (uint32_t(now - last_sample) >= cfg::SAMPLE_MS) { last_sample = now; sample(now); }
  esp_task_wdt_reset(); delay(1);
}
