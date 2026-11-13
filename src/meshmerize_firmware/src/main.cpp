// Standalone competition adapter: no ROS agent, computer or wireless link is
// required. Navigation/PID/graph logic comes from the shared, tested header.
#include "meshmerize_controller/controller.hpp"
#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <Wire.h>
#include <esp_task_wdt.h>
#include "hardware_config.hpp"
using namespace meshmerize;
namespace hw=hardware;

namespace {
Config configuration() {
  Config c; c.wheel_max=hw::MAX_WHEEL_SPEED; c.wheel_separation=hw::WHEEL_SEPARATION;
  c.loss_timeout = 3.0;
  return c;
}
Controller controller(configuration());
Reflectance sensors;
Preferences storage;
Pose odometry;
Snapshot route_storage; // large object kept off the small Arduino task stack
struct Calibration { uint32_t magic=0x43414c32; double black[6]{},white[6]{}; uint32_t crc=0; } calibration;
std::array<double,6> minimum{},maximum{};
bool calibrating=false, saved_route=false;
double calibration_start=0, left_integral=0, right_integral=0;
bool imu_ready=false;
double gyro_bias=0;
volatile int32_t left_ticks=0,right_ticks=0;
volatile int8_t left_command_sign=1,right_command_sign=1;
portMUX_TYPE encoder_lock=portMUX_INITIALIZER_UNLOCKED;
int32_t previous_left=0,previous_right=0;
uint32_t last_control=0,last_telemetry=0,last_micros=0;
uint64_t elapsed_micros=0;

void IRAM_ATTR left_encoder() {
  portENTER_CRITICAL_ISR(&encoder_lock);
  left_ticks += left_command_sign * hw::LEFT_ENCODER_SIGN;
  portEXIT_CRITICAL_ISR(&encoder_lock);
}
void IRAM_ATTR right_encoder() {
  portENTER_CRITICAL_ISR(&encoder_lock);
  right_ticks += right_command_sign * hw::RIGHT_ENCODER_SIGN;
  portEXIT_CRITICAL_ISR(&encoder_lock);
}

void pwm(int pin, int channel, double duty) {
  const uint32_t value = uint32_t(clamp(std::abs(duty), 0, 1) * ((1 << hw::PWM_BITS) - 1));
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  (void)channel; ledcWrite(pin, value);
#else
  (void)pin; ledcWrite(channel, value);
#endif
}
void motor(bool left, double duty) {
  const int enable = left ? hw::LEFT_ENABLE : hw::RIGHT_ENABLE;
  const int in1 = left ? hw::LEFT_IN1 : hw::RIGHT_IN1;
  const int in2 = left ? hw::LEFT_IN2 : hw::RIGHT_IN2;
  const int channel = left ? 0 : 1;
  if (left) left_command_sign = (duty >= 0) ? 1 : -1;
  else right_command_sign = (duty >= 0) ? 1 : -1;
  pwm(enable, channel, 0);
  digitalWrite(in1, duty > 0 ? HIGH : LOW);
  digitalWrite(in2, duty < 0 ? HIGH : LOW);
  pwm(enable, channel, duty);
}
void stop_motors() { motor(true,0);motor(false,0);left_integral=right_integral=0; }
bool hardware_ready() {
  return hw::WIRING_VERIFIED && hw::ENCODER_TICKS_PER_REV>0 && sensors.valid() && !calibrating && (!hw::USE_IMU || imu_ready);
}
bool imu_write(uint8_t reg,uint8_t value) {
  Wire.beginTransmission(hw::IMU_ADDRESS);Wire.write(reg);Wire.write(value);
  return Wire.endTransmission()==0;
}
bool gyro_z(double& rate) {
  Wire.beginTransmission(hw::IMU_ADDRESS);Wire.write(0x47);
  if(Wire.endTransmission(false)!=0 || Wire.requestFrom(hw::IMU_ADDRESS,2)!=2)return false;
  const int16_t value=int16_t((Wire.read()<<8)|Wire.read());
  rate=hw::IMU_YAW_SIGN*value/65.5*PI/180;
  return true;
}
void initialize_imu() {
  if(!hw::USE_IMU || hw::IMU_SDA<0 || hw::IMU_SCL<0)return;
  Wire.begin(hw::IMU_SDA,hw::IMU_SCL);Wire.setClock(400000);Wire.setTimeOut(20);
  if(!imu_write(0x6b,0) || !imu_write(0x1a,3) || !imu_write(0x1b,8))return;
  delay(100);Serial.println("Keep robot STATIONARY for two-second gyro bias calibration");
  double sum=0;
  for(int i=0;i<500;++i){double sample;if(!gyro_z(sample))return;sum+=sample;delay(4);}
  gyro_bias=sum/500;imu_ready=true;
}
double speed_duty(double target,double measured,double dt,double& integral) {
  if(std::abs(target)<.0001) {integral=0;return 0;}
  const double error=target-measured;
  const double proposed=clamp(integral+error*dt,-.4,.4);
  double duty=target/hw::MAX_WHEEL_SPEED+hw::WHEEL_KP*error+hw::WHEEL_KI*proposed;
  if(duty > 0.01) duty += hw::MIN_DUTY;
  else if(duty < -0.01) duty -= hw::MIN_DUTY;
  // Conditional integration prevents wind-up when motor duty is saturated.
  if(std::abs(duty)<1 || error*duty<0) integral=proposed;
  return clamp(duty,-1,1);
}
std::array<double,6> raw_readings() {
  std::array<double,6> raw{};
  for(int i=0;i<6;++i) { int total=0;for(int n=0;n<4;++n) total+=analogRead(hw::SENSOR_PINS[i]);raw[i]=total/4.0; }
  return raw;
}
void save_calibration() {
  for(int i=0;i<6;++i) {calibration.black[i]=sensors.black[i];calibration.white[i]=sensors.white[i];}
  calibration.crc=crc32(&calibration,offsetof(Calibration,crc));
  if(storage.putBytes("cal",&calibration,sizeof(calibration))!=sizeof(calibration)) Serial.println("Calibration storage failed");
}
void calibrate(const std::array<double,6>& raw,double now) {
  for(int i=0;i<6;++i) {minimum[i]=std::min(minimum[i],raw[i]);maximum[i]=std::max(maximum[i],raw[i]);}
  if(now-calibration_start<hw::CALIBRATION_SECONDS) return;
  calibrating=false;
  for(int i=0;i<6;++i) {
    sensors.black[i]=hw::WHITE_HIGH?minimum[i]:maximum[i];
    sensors.white[i]=hw::WHITE_HIGH?maximum[i]:minimum[i];
  }
  if(sensors.valid()) {save_calibration();Serial.println("Calibration saved; motors remain stopped");}
  else Serial.println("Calibration rejected: sweep ALL sensors over white and black");
}
struct Button {
  int pin; bool raw=false,stable=false,long_sent=false;uint32_t changed=0,pressed=0;
  // Return 1 on short release or 2 once on long hold. Unsigned subtraction
  // handles the millis rollover; mechanical bouncing cannot retrigger START.
  int poll(uint32_t now) {
    if(pin<0)return 0;
    const bool down=digitalRead(pin)==LOW;
    if(down!=raw){raw=down;changed=now;}
    if(now-changed>=hw::DEBOUNCE_MS && stable!=raw) {
      stable=raw;
      if(stable){pressed=now;long_sent=false;}
      else if(!long_sent)return 1;
    }
    if(stable && !long_sent && now-pressed>=hw::LONG_PRESS_MS){long_sent=true;return 2;}
    return 0;
  }
} start_button{hw::START_PIN},calibrate_button{hw::CALIBRATE_PIN};
bool hil_mode = false;
std::array<double, 6> hil_input{};
uint32_t hil_last_time = 0;
uint32_t manual_motor_until = 0;
float last_left_duty = 0.0f, last_right_duty = 0.0f;
char serial_buf[96];
uint8_t serial_len = 0;

std::array<double, 6> current_readings() {
  if (hil_mode && (millis() - hil_last_time < 1000)) {
    return hil_input;
  }
  hil_mode = false;
  return raw_readings();
}

bool trigger_start(double now) {
  if (!hardware_ready()) {
    Serial.println("{\"kind\":\"status\",\"msg\":\"START blocked: verify wiring, encoders and calibration\"}");
    return false;
  }
  const auto observation = sensors.process(current_readings());
  if (controller.phase == Phase::RESTART_WAIT) {
    if (controller.relocalize(observation.flags, odometry, now)) return true;
  }
  if (!hil_mode && (!(observation.flags & LINE) || (observation.flags & WIDE))) {
    Serial.println("{\"kind\":\"status\",\"msg\":\"Place robot on START tape before START\"}");
    return false;
  }
  bool ok = controller.start(now, odometry);
  Serial.printf("{\"kind\":\"status\",\"start_accepted\":%s}\n", ok ? "true" : "false");
  return ok;
}

void handle_serial(double now) {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r' || c == '\n') {
      if (serial_len == 0) continue;
      serial_buf[serial_len] = '\0';
      if (!std::strcmp(serial_buf, "START")) {
        trigger_start(now);
      } else if (!std::strcmp(serial_buf, "STOP")) {
        stop_motors(); controller.restart(now);
        Serial.println("{\"kind\":\"status\",\"msg\":\"stopped and restarted\"}");
      } else if (!std::strcmp(serial_buf, "RESET_ENC")) {
        portENTER_CRITICAL(&encoder_lock);
        left_ticks = right_ticks = 0;
        previous_left = previous_right = 0;
        portEXIT_CRITICAL(&encoder_lock);
        Serial.println("{\"kind\":\"status\",\"msg\":\"encoders reset\"}");
      } else if (!std::strcmp(serial_buf, "PING")) {
        // Heartbeat
      } else if (!std::strcmp(serial_buf, "SENSORS")) {
        const auto raw = raw_readings();
        int ldr_l = hw::LEFT_LDR >= 0 ? digitalRead(hw::LEFT_LDR) : -1;
        int ldr_r = hw::RIGHT_LDR >= 0 ? digitalRead(hw::RIGHT_LDR) : -1;
        int btn = hw::START_PIN >= 0 ? digitalRead(hw::START_PIN) : -1;
        int32_t l, r;
        portENTER_CRITICAL(&encoder_lock); l = left_ticks; r = right_ticks; portEXIT_CRITICAL(&encoder_lock);
        Serial.printf("{\"kind\":\"sensors\",\"raw\":[%.1f,%.1f,%.1f,%.1f,%.1f,%.1f],\"ldr\":[%d,%d],\"enc\":[%ld,%ld],\"btn\":%d}\n",
          raw[0], raw[1], raw[2], raw[3], raw[4], raw[5], ldr_l, ldr_r, (long)l, (long)r, btn);
      } else if (!std::strcmp(serial_buf, "LED 1")) {
        if (hw::RED_LED_PIN >= 0) digitalWrite(hw::RED_LED_PIN, HIGH);
        Serial.println("{\"kind\":\"status\",\"msg\":\"LED ON\"}");
      } else if (!std::strcmp(serial_buf, "LED 0")) {
        if (hw::RED_LED_PIN >= 0) digitalWrite(hw::RED_LED_PIN, LOW);
        Serial.println("{\"kind\":\"status\",\"msg\":\"LED OFF\"}");
      } else {
        char side = 0; float duty = 0; unsigned duration = 0;
        if (std::sscanf(serial_buf, "MOTOR %c %f %u", &side, &duty, &duration) == 3) {
          manual_motor_until = millis() + duration;
          last_left_duty = (side == 'L' || side == 'B') ? duty : 0;
          last_right_duty = (side == 'R' || side == 'B') ? duty : 0;
          motor(true, last_left_duty);
          motor(false, last_right_duty);
          Serial.printf("{\"kind\":\"status\",\"msg\":\"manual motor applied\",\"side\":\"%c\",\"duty\":%.2f,\"ms\":%u}\n", side, duty, duration);
        } else {
          float s0, s1, s2, s3, s4, s5;
          if (std::sscanf(serial_buf, "HIL %f %f %f %f %f %f", &s0, &s1, &s2, &s3, &s4, &s5) == 6) {
            hil_mode = true;
            hil_last_time = millis();
            hil_input[0] = s0; hil_input[1] = s1; hil_input[2] = s2;
            hil_input[3] = s3; hil_input[4] = s4; hil_input[5] = s5;
            if (controller.phase == Phase::READY_DRY || controller.phase == Phase::WAIT_ACTUAL) {
              trigger_start(now);
            }
          }
        }
      }
      serial_len = 0;
    } else if (serial_len < sizeof(serial_buf) - 1) {
      serial_buf[serial_len++] = c;
    }
  }
}

void buttons(double now) {
  const int action=start_button.poll(millis());
  if(action==2) {stop_motors();controller.restart(now);}
  if(action==1) {
    trigger_start(now);
  }
  if(calibrate_button.poll(millis()) && controller.phase==Phase::READY_DRY) {
    stop_motors();calibrating=true;calibration_start=now;
    minimum.fill(4095);maximum.fill(0);
    Serial.println("Calibration: move array across black AND white for ten seconds");
  }
}
}

void setup() {
  Serial.begin(115200);
  pinMode(hw::LEFT_ENABLE,OUTPUT);pinMode(hw::RIGHT_ENABLE,OUTPUT);
  digitalWrite(hw::LEFT_ENABLE,LOW);digitalWrite(hw::RIGHT_ENABLE,LOW);
  pinMode(hw::LEFT_IN1,OUTPUT);pinMode(hw::LEFT_IN2,OUTPUT);
  pinMode(hw::RIGHT_IN1,OUTPUT);pinMode(hw::RIGHT_IN2,OUTPUT);
  digitalWrite(hw::LEFT_IN1,LOW);digitalWrite(hw::LEFT_IN2,LOW);
  digitalWrite(hw::RIGHT_IN1,LOW);digitalWrite(hw::RIGHT_IN2,LOW);
  if(hw::RED_LED_PIN>=0){pinMode(hw::RED_LED_PIN,OUTPUT);digitalWrite(hw::RED_LED_PIN,LOW);}
  if(hw::START_PIN>=0)pinMode(hw::START_PIN,INPUT_PULLUP);
  if(hw::CALIBRATE_PIN>=0)pinMode(hw::CALIBRATE_PIN,INPUT_PULLUP);
  for(int pin:hw::SENSOR_PINS)pinMode(pin,INPUT);
  if(hw::LEFT_ENC>=0){pinMode(hw::LEFT_ENC,INPUT);attachInterrupt(hw::LEFT_ENC,left_encoder,CHANGE);}
  if(hw::RIGHT_ENC>=0){pinMode(hw::RIGHT_ENC,INPUT);attachInterrupt(hw::RIGHT_ENC,right_encoder,CHANGE);}
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(hw::LEFT_ENABLE,hw::PWM_HZ,hw::PWM_BITS);
  ledcAttach(hw::RIGHT_ENABLE,hw::PWM_HZ,hw::PWM_BITS);
#else
  ledcSetup(0,hw::PWM_HZ,hw::PWM_BITS);ledcAttachPin(hw::LEFT_ENABLE,0);
  ledcSetup(1,hw::PWM_HZ,hw::PWM_BITS);ledcAttachPin(hw::RIGHT_ENABLE,1);
#endif
  stop_motors();analogReadResolution(12);analogSetAttenuation(ADC_11db);
  WiFi.mode(WIFI_OFF);btStop(); // no remote control or map download in a match
  initialize_imu();
  storage.begin("meshmerize",false);
  if(storage.getBytesLength("cal")==sizeof(calibration) && storage.getBytes("cal",&calibration,sizeof(calibration))==sizeof(calibration) &&
     calibration.magic==0x43414c32 && calibration.crc==crc32(&calibration,offsetof(Calibration,crc))) {
    for(int i=0;i<6;++i){sensors.black[i]=calibration.black[i];sensors.white[i]=calibration.white[i];}
  }
  if(!sensors.valid()) {
    for(int i=0;i<6;++i){
      sensors.black[i] = hw::DEFAULT_BLACK;
      sensors.white[i] = hw::DEFAULT_WHITE;
    }
  }
  // A route is saved for inspection, never automatically restored after reset:
  // power loss cannot reset an ongoing competition clock and resume that match.
#if ESP_IDF_VERSION_MAJOR >= 5
  esp_task_wdt_config_t wdt{};wdt.timeout_ms=1000;wdt.trigger_panic=true;
  esp_task_wdt_reconfigure(&wdt);esp_task_wdt_add(nullptr);
#else
  esp_task_wdt_init(1,true);esp_task_wdt_add(nullptr);
#endif
  last_micros=last_control=micros();
  Serial.println("Meshmerize ready: short START=phase start; hold START=restart; CAL=pre-run calibration; HIL supported");
}

void loop() {
  esp_task_wdt_reset();
  const uint32_t us=micros();elapsed_micros+=uint32_t(us-last_micros);last_micros=us;
  const double now=elapsed_micros/1e6;
  handle_serial(now);
  controller.tick(now);buttons(now);
  if(uint32_t(us-last_control)<hw::CONTROL_US){delay(1);return;}
  const double dt=uint32_t(us-last_control)/1e6;last_control=us;
  int32_t l,r;
  portENTER_CRITICAL(&encoder_lock);l=left_ticks;r=right_ticks;portEXIT_CRITICAL(&encoder_lock);
  // The measured tick rate is mandatory; an unconfigured bot never drives.
  const double metres_per_tick=hw::ENCODER_TICKS_PER_REV>0?2*PI*hw::WHEEL_RADIUS/hw::ENCODER_TICKS_PER_REV:0;
  double dl=(int32_t(uint32_t(l)-uint32_t(previous_left)))*metres_per_tick;
  double dr=(int32_t(uint32_t(r)-uint32_t(previous_right)))*metres_per_tick;
  previous_left=l;previous_right=r;
  if (hil_mode && dl == 0 && dr == 0 && (last_left_duty != 0 || last_right_duty != 0)) {
    dl = last_left_duty * hw::MAX_WHEEL_SPEED * dt;
    dr = last_right_duty * hw::MAX_WHEEL_SPEED * dt;
  }
  const double ds=(dl+dr)/2;
  double dyaw=(dr-dl)/hw::WHEEL_SEPARATION;
  if(hw::USE_IMU) {
    double rate;
    if(!imu_ready || !gyro_z(rate)) {imu_ready=false;controller.stale();stop_motors();}
    else dyaw=(rate-gyro_bias)*dt;
  }
  odometry.x+=ds*std::cos(odometry.yaw+dyaw/2);odometry.y+=ds*std::sin(odometry.yaw+dyaw/2);
  odometry.yaw=wrap(odometry.yaw+dyaw);
  const auto raw=current_readings();if(calibrating && !hil_mode)calibrate(raw,now);
  if(dt>.1)controller.stale(); // delayed computation must not keep driving
  Command cmd{};
  if(hardware_ready())cmd=controller.update(now,odometry,sensors.process(raw));
  if (millis() < manual_motor_until) {
    // Manual motor test active - keep running
  } else if (!hardware_ready() || !controller.running()) {
    stop_motors(); last_left_duty = last_right_duty = 0;
  } else {
    last_left_duty = speed_duty(cmd.linear-cmd.angular*hw::WHEEL_SEPARATION/2,dl/dt,dt,left_integral);
    last_right_duty = speed_duty(cmd.linear+cmd.angular*hw::WHEEL_SEPARATION/2,dr/dt,dt,right_integral);
    motor(true,last_left_duty);
    motor(false,last_right_duty);
  }
  digitalWrite(hw::RED_LED_PIN,controller.led?HIGH:LOW);
  if(controller.phase==Phase::WAIT_ACTUAL && !saved_route) {
    stop_motors();controller.write_snapshot(route_storage);
    saved_route=storage.putBytes("route",&route_storage,sizeof(route_storage))==sizeof(route_storage);
    if(!saved_route)Serial.println("Route storage failed; live RAM route remains usable");
  }
  if(hil_mode || uint32_t(millis()-last_telemetry)>=hw::TELEMETRY_MS) {
    last_telemetry=millis();
    Serial.printf("{\"kind\":\"telemetry\",\"ms\":%lu,\"phase\":%d,\"motion\":%d,\"cmd\":[%.3f,%.3f],\"duty\":[%.3f,%.3f],\"enc\":[%ld,%ld],\"nodes\":%d,\"dry\":%.2f,\"act\":%.2f}\n",
      millis(), int(controller.phase), int(controller.motion), cmd.linear, cmd.angular,
      last_left_duty, last_right_duty, (long)l, (long)r,
      controller.graph.count, controller.dry_elapsed, controller.actual_elapsed);
  }
}
