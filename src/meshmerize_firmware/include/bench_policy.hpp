#pragma once
// Host-testable safety policy, independent of Arduino and motor GPIOs.
#include <cmath>
#include <cstdint>

namespace bench {
class Policy {
public:
  bool armed = false, active = false;
  float left = 0, right = 0;
  const float maximum_duty;
  const uint32_t maximum_burst, link_timeout, arm_timeout;
  explicit Policy(float duty = .30f, uint32_t burst = 3000,
                  uint32_t link = 750, uint32_t arm = 5000)
      : maximum_duty(duty), maximum_burst(burst), link_timeout(link), arm_timeout(arm) {}

  bool arm(bool verified, uint32_t now) {
    stop();
    if (!verified) return false;
    armed = true; armed_at = last_ping = now;
    return true;
  }
  void ping(uint32_t now) { last_ping = now; }
  bool motor(char side, float duty, uint32_t duration, uint32_t now) {
    tick(now);
    if (!armed || active || !std::isfinite(duty) || duty == 0 ||
        std::abs(duty) > maximum_duty || !duration || duration > maximum_burst ||
        (side != 'L' && side != 'R' && side != 'B')) {
      stop(); return false;
    }
    left = side == 'R' ? 0 : duty;
    right = side == 'L' ? 0 : duty;
    burst_at = now; burst_length = duration; active = true;
    return true;
  }
  void tick(uint32_t now) {
    // Unsigned elapsed arithmetic remains valid across millis() rollover.
    if (armed && (uint32_t(now - last_ping) >= link_timeout ||
        (!active && uint32_t(now - armed_at) >= arm_timeout) ||
        (active && uint32_t(now - burst_at) >= burst_length))) stop();
  }
  void stop() { armed = active = false; left = right = 0; }
private:
  uint32_t armed_at = 0, last_ping = 0, burst_at = 0, burst_length = 0;
};
}
