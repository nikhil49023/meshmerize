#include "bench_policy.hpp"
#include <cstdlib>
#include <iostream>
#include <limits>
static int checks = 0;
static void require(bool valid, const char* message) {
  ++checks;
  if (!valid) { std::cerr << message << '\n'; std::exit(1); }
}
int main() {
  bench::Policy p;
  require(!p.arm(false, 0) && !p.motor('L', .2, 1000, 0), "unverified motors blocked");
  require(p.arm(true, 0) && p.motor('L', .2, 1000, 0) && p.right == 0, "single motor burst");
  p.tick(750); require(!p.active && p.left == 0, "link loss stops and disarms");
  p.arm(true, 0); p.motor('B', -.2, 1000, 0); p.ping(600); p.tick(999);
  require(p.active && p.left < 0 && p.right < 0, "bounded reverse burst with keepalive");
  p.tick(1000); require(!p.active && !p.armed, "duration stops exactly at deadline");
  p.arm(true, 0); require(!p.motor('L', .31, 1000, 0), "excess duty rejected");
  p.arm(true, 0); require(!p.motor('L', std::numeric_limits<float>::quiet_NaN(), 1000, 0), "NaN rejected");
  p.arm(true, 0); require(!p.motor('B', .2, 3001, 0), "excess duration rejected");
  p.arm(true, 0); require(!p.motor('X', .2, 1000, 0), "unknown motor rejected");
  p.arm(true, 0); p.motor('L', .2, 1000, 0);
  require(!p.motor('L', -.2, 1000, 10) && !p.active, "active reversal rejected and stopped");
  const uint32_t start = 0xffffff00u;
  p.arm(true, start); p.motor('R', .2, 500, start); p.ping(start + 300); p.tick(start + 499);
  require(p.active, "rollover does not end burst early");
  p.tick(start + 500); require(!p.active, "rollover-safe duration");
  p.arm(true, 0); for (uint32_t now = 500; now <= 5000; now += 500) { p.ping(now); p.tick(now); }
  require(!p.armed, "idle arm expires despite keepalive");
  p.arm(true, 0); p.motor('B', .2, 1000, 0); p.stop();
  require(!p.armed && !p.active && p.left == 0 && p.right == 0, "STOP always clears both outputs");
  std::cout << checks << " bench policy checks passed\n";
}
