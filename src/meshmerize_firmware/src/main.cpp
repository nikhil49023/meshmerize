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
volatile uint8_t left_ab=0,right_ab=0;
portMUX_TYPE encoder_lock=portMUX_INITIALIZER_UNLOCKED;
DRAM_ATTR int8_t encoder_transitions[16]={0,-1,1,0,1,0,0,-1,-1,0,0,1,0,1,-1,0};
int32_t previous_left=0,previous_right=0;
uint32_t last_control=0,last_telemetry=0,last_micros=0;
uint64_t elapsed_micros=0;

// Both edges of both signals are counted (x4 quadrature). Invalid two-bit
// transitions contribute zero. Use pull-ups appropriate to encoder voltage.
void IRAM_ATTR encoder(bool left) {
  const uint8_t next=(digitalRead(left?hw::LEFT_ENC_A:hw::RIGHT_ENC_A)<<1)|
                      digitalRead(left?hw::LEFT_ENC_B:hw::RIGHT_ENC_B);
  portENTER_CRITICAL_ISR(&encoder_lock);
  if(left) { left_ticks+=encoder_transitions[(left_ab<<2)|next]*hw::LEFT_ENCODER_SIGN; left_ab=next; }
  else { right_ticks+=encoder_transitions[(right_ab<<2)|next]*hw::RIGHT_ENCODER_SIGN; right_ab=next; }
  portEXIT_CRITICAL_ISR(&encoder_lock);
}
void IRAM_ATTR left_encoder(){encoder(true);}
void IRAM_ATTR right_encoder(){encoder(false);}

void pwm(int pin,int channel,double duty) {
  const uint32_t value=uint32_t(clamp(std::abs(duty),0,1)*((1<<hw::PWM_BITS)-1));
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  (void)channel; ledcWrite(pin,value);
#else
  (void)pin; ledcWrite(channel,value);
#endif
}
void motor(bool left,double duty) {
  const bool forward_high=left?hw::LEFT_FORWARD_HIGH:hw::RIGHT_FORWARD_HIGH;
  digitalWrite(left?hw::LEFT_DIR:hw::RIGHT_DIR,(duty>=0)==forward_high?HIGH:LOW);
  pwm(left?hw::LEFT_PWM:hw::RIGHT_PWM,left?0:1,duty);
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
  if(!hw::USE_IMU)return;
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
  const double duty=target/hw::MAX_WHEEL_SPEED+hw::WHEEL_KP*error+hw::WHEEL_KI*proposed;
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
void buttons(double now) {
  const int action=start_button.poll(millis());
  if(action==2) {stop_motors();controller.restart(now);}
  if(action==1) {
    if(!hardware_ready()){Serial.println("START blocked: verify wiring, encoders and calibration");return;}
    const auto observation=sensors.process(raw_readings());
    if(controller.phase==Phase::RESTART_WAIT) {
      if(controller.relocalize(observation.flags,odometry,now)) return;
    }
    if(!(observation.flags&LINE) || (observation.flags&WIDE)){Serial.println("Place robot on START tape before START");return;}
    if(!controller.start(now,odometry)) Serial.println("START rejected by phase or ambiguous localization");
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
  pinMode(hw::LEFT_PWM,OUTPUT);pinMode(hw::RIGHT_PWM,OUTPUT);
  digitalWrite(hw::LEFT_PWM,LOW);digitalWrite(hw::RIGHT_PWM,LOW);
  pinMode(hw::LEFT_DIR,OUTPUT);pinMode(hw::RIGHT_DIR,OUTPUT);
  pinMode(hw::RED_LED_PIN,OUTPUT);digitalWrite(hw::RED_LED_PIN,LOW);
  pinMode(hw::START_PIN,INPUT_PULLUP);pinMode(hw::CALIBRATE_PIN,INPUT_PULLUP);
  for(int pin:hw::SENSOR_PINS)pinMode(pin,INPUT);
  for(int pin:{hw::LEFT_ENC_A,hw::LEFT_ENC_B,hw::RIGHT_ENC_A,hw::RIGHT_ENC_B})pinMode(pin,INPUT_PULLUP);
  left_ab=(digitalRead(hw::LEFT_ENC_A)<<1)|digitalRead(hw::LEFT_ENC_B);
  right_ab=(digitalRead(hw::RIGHT_ENC_A)<<1)|digitalRead(hw::RIGHT_ENC_B);
  attachInterrupt(hw::LEFT_ENC_A,left_encoder,CHANGE);attachInterrupt(hw::LEFT_ENC_B,left_encoder,CHANGE);
  attachInterrupt(hw::RIGHT_ENC_A,right_encoder,CHANGE);attachInterrupt(hw::RIGHT_ENC_B,right_encoder,CHANGE);
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(hw::LEFT_PWM,hw::PWM_HZ,hw::PWM_BITS);ledcAttach(hw::RIGHT_PWM,hw::PWM_HZ,hw::PWM_BITS);
#else
  ledcSetup(0,hw::PWM_HZ,hw::PWM_BITS);ledcSetup(1,hw::PWM_HZ,hw::PWM_BITS);
  ledcAttachPin(hw::LEFT_PWM,0);ledcAttachPin(hw::RIGHT_PWM,1);
#endif
  stop_motors();analogReadResolution(12);analogSetAttenuation(ADC_11db);
  WiFi.mode(WIFI_OFF);btStop(); // no remote control or map download in a match
  initialize_imu();
  storage.begin("meshmerize",false);
  if(storage.getBytesLength("cal")==sizeof(calibration) && storage.getBytes("cal",&calibration,sizeof(calibration))==sizeof(calibration) &&
     calibration.magic==0x43414c32 && calibration.crc==crc32(&calibration,offsetof(Calibration,crc))) {
    for(int i=0;i<6;++i){sensors.black[i]=calibration.black[i];sensors.white[i]=calibration.white[i];}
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
  Serial.println("Meshmerize ready: short START=phase start; hold START=restart; CAL=pre-run calibration");
}

void loop() {
  esp_task_wdt_reset();
  const uint32_t us=micros();elapsed_micros+=uint32_t(us-last_micros);last_micros=us;
  const double now=elapsed_micros/1e6;
  controller.tick(now);buttons(now);
  if(uint32_t(us-last_control)<hw::CONTROL_US){delay(1);return;}
  const double dt=uint32_t(us-last_control)/1e6;last_control=us;
  int32_t l,r;
  portENTER_CRITICAL(&encoder_lock);l=left_ticks;r=right_ticks;portEXIT_CRITICAL(&encoder_lock);
  // The measured tick rate is mandatory; an unconfigured bot never drives.
  const double metres_per_tick=hw::ENCODER_TICKS_PER_REV>0?2*PI*hw::WHEEL_RADIUS/hw::ENCODER_TICKS_PER_REV:0;
  const double dl=(int32_t(uint32_t(l)-uint32_t(previous_left)))*metres_per_tick;
  const double dr=(int32_t(uint32_t(r)-uint32_t(previous_right)))*metres_per_tick;
  previous_left=l;previous_right=r;
  const double ds=(dl+dr)/2;
  double dyaw=(dr-dl)/hw::WHEEL_SEPARATION;
  if(hw::USE_IMU) {
    double rate;
    if(!imu_ready || !gyro_z(rate)) {imu_ready=false;controller.stale();stop_motors();}
    else dyaw=(rate-gyro_bias)*dt;
  }
  odometry.x+=ds*std::cos(odometry.yaw+dyaw/2);odometry.y+=ds*std::sin(odometry.yaw+dyaw/2);
  odometry.yaw=wrap(odometry.yaw+dyaw);
  const auto raw=raw_readings();if(calibrating)calibrate(raw,now);
  if(dt>.1)controller.stale(); // delayed computation must not keep driving
  Command cmd{};
  if(hardware_ready())cmd=controller.update(now,odometry,sensors.process(raw));
  if(!hardware_ready() || !controller.running())stop_motors();
  else {
    motor(true,speed_duty(cmd.linear-cmd.angular*hw::WHEEL_SEPARATION/2,dl/dt,dt,left_integral));
    motor(false,speed_duty(cmd.linear+cmd.angular*hw::WHEEL_SEPARATION/2,dr/dt,dt,right_integral));
  }
  digitalWrite(hw::RED_LED_PIN,controller.led?HIGH:LOW);
  if(controller.phase==Phase::WAIT_ACTUAL && !saved_route) {
    stop_motors();controller.write_snapshot(route_storage);
    saved_route=storage.putBytes("route",&route_storage,sizeof(route_storage))==sizeof(route_storage);
    if(!saved_route)Serial.println("Route storage failed; live RAM route remains usable");
  }
  if(uint32_t(millis()-last_telemetry)>=hw::TELEMETRY_MS) {
    last_telemetry=millis();
    Serial.printf("phase=%d fault=%d nodes=%d dry=%.2f actual=%.2f restarts=%d ready=%d\n",
      int(controller.phase),int(controller.fault),controller.graph.count,controller.dry_elapsed,
      controller.actual_elapsed,controller.restarts,hardware_ready());
  }
}
