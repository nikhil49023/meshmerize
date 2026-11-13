// Lab component characterization matching the physical robot circuit.
// Verified for: L298N driver, 6-ch IR sensor, dual LDRs, and wheel encoders.
#include <Arduino.h>
#include <WiFi.h>
#include <Wire.h>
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
bool imu_detected = false;
uint8_t imu_whoami = 0;
float gyro_z_dps = 0.0f;
volatile int32_t left_ticks = 0;
volatile int32_t right_ticks = 0;

void IRAM_ATTR left_encoder_isr() {
  left_ticks++;
}
void IRAM_ATTR right_encoder_isr() {
  right_ticks++;
}

void init_imu(int sda = cfg::IMU_SDA, int scl = cfg::IMU_SCL, uint8_t addr = cfg::IMU_ADDRESS) {
  if (sda < 0 || scl < 0) return;
  Wire.end();
  Wire.begin(sda, scl);
  Wire.setClock(100000);
  Wire.setTimeOut(30);
  Wire.beginTransmission(addr);
  if (Wire.endTransmission() == 0) {
    Wire.beginTransmission(addr);
    Wire.write(0x75);
    if (Wire.endTransmission(false) == 0 && Wire.requestFrom(addr, (uint8_t)1) == 1) {
      imu_whoami = Wire.read();
      imu_detected = true;
      Wire.beginTransmission(addr);
      Wire.write(0x6B);
      Wire.write(0x00);
      Wire.endTransmission();
    }
  }
}

void scan_i2c() {
  if (cfg::IMU_SDA < 0 || cfg::IMU_SCL < 0) {
    Serial.println("{\"kind\":\"i2c_found\",\"count\":0,\"message\":\"I2C disabled in config (GPIO 16/17 assigned to LDRs)\"}");
    return;
  }
  const struct { int sda; int scl; const char* name; } buses[] = {
    {16, 17, "SDA=16, SCL=17 (Schematic)"},
    {17, 16, "SDA=17, SCL=16 (Reversed)"},
    {21, 22, "SDA=21, SCL=22 (ESP32 Default)"},
    {22, 21, "SDA=22, SCL=21 (Reversed Default)"}
  };
  int found_count = 0;
  for (const auto& b : buses) {
    Wire.end();
    Wire.begin(b.sda, b.scl);
    Wire.setClock(100000);
    Wire.setTimeOut(30);
    delay(5);
    for (uint8_t a = 1; a < 127; ++a) {
      Wire.beginTransmission(a);
      if (Wire.endTransmission() == 0) {
        found_count++;
        uint8_t who = 0;
        Wire.beginTransmission(a);
        Wire.write(0x75);
        if (Wire.endTransmission(false) == 0 && Wire.requestFrom(a, (uint8_t)1) == 1) {
          who = Wire.read();
        }
        Serial.printf("{\"kind\":\"i2c_found\",\"bus\":\"%s\",\"addr\":\"0x%02X\",\"whoami\":\"0x%02X\"}\n",
                      b.name, a, who);
        if (a == 0x68 || a == 0x69 || who == 0x68 || who == 0x70 || who == 0x72) {
          imu_detected = true;
          imu_whoami = who;
          Wire.beginTransmission(a);
          Wire.write(0x6B);
          Wire.write(0x00);
          Wire.endTransmission();
        }
      }
    }
  }
  if (!found_count) {
    Serial.println("{\"kind\":\"i2c_found\",\"count\":0,\"message\":\"No I2C devices responded on any tested pins\"}");
  }
  Wire.end();
  if (cfg::IMU_SDA >= 0 && cfg::IMU_SCL >= 0) {
    Wire.begin(cfg::IMU_SDA, cfg::IMU_SCL);
    Wire.setClock(100000);
  }
}

void read_imu() {
  if (!imu_detected || cfg::IMU_SDA < 0) return;
  Wire.beginTransmission(cfg::IMU_ADDRESS);
  Wire.write(0x47);
  if (Wire.endTransmission(false) == 0 && Wire.requestFrom(cfg::IMU_ADDRESS, 2) == 2) {
    const int16_t gz = int16_t((Wire.read() << 8) | Wire.read());
    gyro_z_dps = gz / 65.5f;
  }
}

void print_diag() {
  Serial.print("{\"kind\":\"diag\",\"gpio\":{");
  const int pins[] = {32, 33, 25, 26, 27, 14, 23, 22, 18, 19, 21, 5, 34, 35, 16, 17, 13, 4};
  for (size_t i = 0; i < sizeof(pins)/sizeof(pins[0]); ++i) {
    int p = pins[i];
    int d = digitalRead(p);
    int raw = (p == 32 || p == 33 || p == 25 || p == 26 || p == 27 || p == 14 || p == 34 || p == 35 || p == 13 || p == 4) ? analogRead(p) : -1;
    Serial.printf("%s\"%d\":{\"d\":%d,\"adc\":%d}", i ? "," : "", p, d, raw);
  }
  Serial.println("}}");
}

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
                  "\"max_duty\":%.3f,\"max_burst_ms\":%u,\"link_timeout_ms\":%u,\"imu_detected\":%s,\"imu_whoami\":\"0x%02X\"}\n",
                  cfg::MOTOR_WIRING_VERIFIED ? "true" : "false",
                  cfg::SENSOR_VOLTAGES_VERIFIED ? "true" : "false",
                  cfg::MAX_DUTY, cfg::MAX_BURST_MS, cfg::LINK_TIMEOUT_MS,
                  imu_detected ? "true" : "false", imu_whoami);
  } else if (!std::strcmp(command, "LED 1")) {
    if (cfg::LED_PIN >= 0) digitalWrite(cfg::LED_PIN, HIGH);
    reply(true, "LED ON");
  } else if (!std::strcmp(command, "LED 0")) {
    if (cfg::LED_PIN >= 0) digitalWrite(cfg::LED_PIN, LOW);
    reply(true, "LED OFF");
  } else if (!std::strcmp(command, "RESET_ENC")) {
    left_ticks = right_ticks = 0;
    reply(true, "encoder ticks reset to 0");
  } else if (!std::strcmp(command, "SCAN")) {
    scan_i2c(); reply(imu_detected, imu_detected ? "IMU detected" : "No IMU detected on scanned buses");
  } else if (!std::strcmp(command, "DIAG")) {
    print_diag(); reply(true, "diagnostics reported");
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
  uint8_t dig[6]{};
  for (size_t i = 0; i < 6; ++i) {
    raw[i] = analogRead(cfg::SENSOR_PINS[i]);
    millivolts[i] = analogReadMilliVolts(cfg::SENSOR_PINS[i]);
    dig[i] = digitalRead(cfg::SENSOR_PINS[i]);
  }
  Serial.print('[');
  for (size_t i = 0; i < 6; ++i) Serial.printf("%s%u", i ? "," : "", raw[i]);
  Serial.print("],\"adc_mv\":[");
  for (size_t i = 0; i < 6; ++i) Serial.printf("%s%u", i ? "," : "", millivolts[i]);
  read_imu();
  Serial.print("],\"digital\":[");
  for (size_t i = 0; i < 6; ++i) Serial.printf("%s%u", i ? "," : "", dig[i]);
  const int ldr_l = cfg::LEFT_LDR >= 0 ? digitalRead(cfg::LEFT_LDR) : -1;
  const int ldr_r = cfg::RIGHT_LDR >= 0 ? digitalRead(cfg::RIGHT_LDR) : -1;
  Serial.printf("],\"ldr\":[%d,%d],\"enc\":[%ld,%ld],\"btn_start\":%s,\"btn_cal\":%s,\"imu_ok\":%s,\"gyro_z\":%.2f}\n",
                ldr_l, ldr_r,
                (long)left_ticks, (long)right_ticks,
                (cfg::STOP_BUTTON >= 0 && digitalRead(cfg::STOP_BUTTON) == LOW) ? "true" : "false",
                (cfg::CAL_BUTTON >= 0 && digitalRead(cfg::CAL_BUTTON) == LOW) ? "true" : "false",
                imu_detected ? "true" : "false", gyro_z_dps);
}
}

void setup() {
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
  apply();
  if (cfg::STOP_BUTTON >= 0) pinMode(cfg::STOP_BUTTON, INPUT_PULLUP);
  if (cfg::CAL_BUTTON >= 0) pinMode(cfg::CAL_BUTTON, INPUT_PULLUP);
  if (cfg::LED_PIN >= 0) { pinMode(cfg::LED_PIN, OUTPUT); digitalWrite(cfg::LED_PIN, LOW); }
  for (int pin : cfg::SENSOR_PINS) pinMode(pin, INPUT);
  if (cfg::LEFT_ENC >= 0) {
    pinMode(cfg::LEFT_ENC, INPUT);
    attachInterrupt(cfg::LEFT_ENC, left_encoder_isr, CHANGE);
  }
  if (cfg::RIGHT_ENC >= 0) {
    pinMode(cfg::RIGHT_ENC, INPUT);
    attachInterrupt(cfg::RIGHT_ENC, right_encoder_isr, CHANGE);
  }
  if (cfg::LEFT_LDR >= 0) pinMode(cfg::LEFT_LDR, INPUT_PULLUP);
  if (cfg::RIGHT_LDR >= 0) pinMode(cfg::RIGHT_LDR, INPUT_PULLUP);

  Serial.begin(115200); WiFi.mode(WIFI_OFF); btStop();
  init_imu();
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
  const bool stop_pressed = (cfg::STOP_BUTTON >= 0) && (digitalRead(cfg::STOP_BUTTON) == LOW);
  if (stop_pressed) policy.stop();
  apply();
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
