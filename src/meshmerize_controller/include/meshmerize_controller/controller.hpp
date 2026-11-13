#pragma once
// One dependency-free implementation runs on the desktop and on the ESP32.
// Coordinates are metres in a LOCAL frame established by the first START press.
// No arena map, finish coordinates or checkpoint coordinates enter this code.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

namespace meshmerize {
constexpr double PI = 3.14159265358979323846;
constexpr int MAX_NODES = 128;
inline double clamp(double x, double lo, double hi) { return std::max(lo, std::min(hi, x)); }
inline double wrap(double x) { return std::atan2(std::sin(x), std::cos(x)); }
inline int opposite(int d) { return (d + 2) % 4; }
inline int cardinal(double yaw) { return (int(std::lround(yaw / (PI / 2))) % 4 + 4) % 4; }
struct Pose { double x = 0, y = 0, yaw = 0; };
enum Feature : unsigned { LINE = 1, LEFT = 2, RIGHT = 4, STRAIGHT = 8, WIDE = 16 };
struct Observation { double error = 0; unsigned flags = 0; };
struct Command { double linear = 0, angular = 0; };
struct ReplayDiagnostic {
  int expected_node = -1;
  uint8_t observed_ports = 0, expected_ports = 0, failed_checks = 0;
  double observed_distance = 0, expected_distance = 0;
};
enum class Phase : int { READY_DRY, DRY, WAIT_ACTUAL, ACTUAL, COMPLETED, RESTART_WAIT, FAULT, TIMEOUT };
enum class Motion : int { TRACK, PROBE, TURN, REACQUIRE, CLEAR, RECOVER };
enum class Fault : int { NONE, INPUT, STALE, TURN_TIMEOUT, LINE_LOST, MAP_CAPACITY, MAP_CONFLICT, REPLAY_MISMATCH, RELOCALIZATION };

struct Config {
  double kp = 2.0, ki = 0.02, kd = 0.06;
  double dry_speed = 0.148, actual_speed = 0.168;
  double wheel_max = 0.21049, wheel_separation = 0.1534;
  double sensor_offset = 0.110, line_width = 0.030;
  double node_tolerance = 0.035, heading_tolerance = 0.055;
  double finish_distance = 0.075, clear_distance = 0.035;
  double turn_timeout = 5.0, loss_timeout = 1.0;
  // Experiment controls: defaults preserve the validated CAD behaviour.
  // Braking time must be calibrated on the rolling robot before reducing it.
  double probe_speed_ratio = 0.65, turn_gain = 3.0;
  double turn_maximum_rate = 1.5, turn_brake_seconds = 0.30;
  double match_limit = 330.0, actual_limit = 150.0;
  bool valid() const {
    const double values[] = {kp, ki, kd, dry_speed, actual_speed, wheel_max, wheel_separation,
      sensor_offset, line_width, node_tolerance, heading_tolerance, finish_distance,
      clear_distance, turn_timeout, loss_timeout, match_limit, actual_limit,
      probe_speed_ratio, turn_gain, turn_maximum_rate, turn_brake_seconds};
    for (double v : values) if (!std::isfinite(v) || v < 0) return false;
    return wheel_max > 0 && wheel_separation > 0 && line_width > 0 && node_tolerance > 0 &&
      sensor_offset > 0 && finish_distance > line_width && turn_timeout > 0 && loss_timeout > 0 &&
      match_limit > 0 && actual_limit > 0 && probe_speed_ratio > 0 && probe_speed_ratio <= 1 &&
      turn_gain > 0 && turn_maximum_rate > 0 && turn_brake_seconds < turn_timeout;
  }
};

struct Node {
  double x = 0, y = 0;
  uint8_t ports = 0;
  std::array<int16_t, 4> neighbor{{-1, -1, -1, -1}};
  std::array<double, 4> length{{0, 0, 0, 0}};
  std::array<uint16_t, 4> traversals{{0, 0, 0, 0}};
};
struct Route { std::array<int16_t, MAX_NODES> nodes{}; int count = 0; double distance = 0; };

class Graph {
public:
  std::array<Node, MAX_NODES> nodes{};
  int count = 0;
  int observe(double x, double y, uint8_t ports, double tolerance) {
    int match = -1;
    for (int i = 0; i < count; ++i) {
      if (std::hypot(nodes[i].x - x, nodes[i].y - y) <= tolerance) {
        if (match >= 0) return -2; // Ambiguous loop closure: never silently merge two nodes.
        match = i;
      }
    }
    if (match < 0) {
      if (count == MAX_NODES) return -3;
      match = count++;
      nodes[match].x = x; nodes[match].y = y;
    }
    nodes[match].ports |= ports;
    return match;
  }
  bool connect(int a, int direction, int b, double distance) {
    if (a < 0 || b < 0 || a >= count || b >= count || a == b || direction < 0 || direction > 3 ||
        !std::isfinite(distance) || distance <= 0) return false;
    const int back = opposite(direction);
    auto &na = nodes[a]; auto &nb = nodes[b];
    if ((na.neighbor[direction] >= 0 && na.neighbor[direction] != b) ||
        (nb.neighbor[back] >= 0 && nb.neighbor[back] != a)) return false;
    // First measured traversal defines length. Subsequent traversals validate topology.
    if (na.neighbor[direction] < 0) na.length[direction] = nb.length[back] = distance;
    na.neighbor[direction] = int16_t(b); nb.neighbor[back] = int16_t(a);
    na.ports |= uint8_t(1u << direction); nb.ports |= uint8_t(1u << back);
    if (na.traversals[direction] < 65535) ++na.traversals[direction];
    if (nb.traversals[back] < 65535) ++nb.traversals[back];
    return true;
  }
  Route shortest(int source, int target) const {
    Route result;
    if (source < 0 || target < 0 || source >= count || target >= count) return result;
    std::array<double, MAX_NODES> distance; distance.fill(std::numeric_limits<double>::infinity());
    std::array<int16_t, MAX_NODES> parent; parent.fill(-1);
    std::array<bool, MAX_NODES> used{}; distance[source] = 0;
    for (int step = 0; step < count; ++step) {
      int u = -1;
      for (int i = 0; i < count; ++i) if (!used[i] && (u < 0 || distance[i] < distance[u])) u = i;
      if (u < 0 || !std::isfinite(distance[u])) break;
      used[u] = true;
      if (u == target) break;
      for (int d = 0; d < 4; ++d) {
        int v = nodes[u].neighbor[d];
        if (v >= 0 && distance[u] + nodes[u].length[d] < distance[v]) {
          distance[v] = distance[u] + nodes[u].length[d]; parent[v] = int16_t(u);
        }
      }
    }
    if (!std::isfinite(distance[target])) return result;
    std::array<int16_t, MAX_NODES> reversed{}; int n = 0;
    for (int u = target; u >= 0 && n < MAX_NODES; u = parent[u]) {
      reversed[n++] = int16_t(u); if (u == source) break;
    }
    if (n == 0 || reversed[n - 1] != source) return result;
    result.count = n; result.distance = distance[target];
    for (int i = 0; i < n; ++i) result.nodes[i] = reversed[n - 1 - i];
    return result;
  }
  bool frontier(int n) const {
    for (int d = 0; d < 4; ++d) if ((nodes[n].ports & (1u << d)) && nodes[n].neighbor[d] < 0) return true;
    return false;
  }
  bool fully_explored() const {
    for (int i = 0; i < count; ++i) if (frontier(i)) return false;
    return count > 0;
  }
  int direction_to(int source, int neighbor) const {
    for (int d = 0; d < 4; ++d) if (nodes[source].neighbor[d] == neighbor) return d;
    return -1;
  }
};

// All six ADC channels use independent black/white calibration. White may have
// lower ADC voltage than black; the signed denominator handles either polarity.
class Reflectance {
public:
  std::array<double, 6> black{}, white{}, values{};
  bool valid() const {
    for (int i = 0; i < 6; ++i) if (!std::isfinite(black[i]) || !std::isfinite(white[i]) ||
      std::abs(white[i] - black[i]) < 100) return false;
    return true;
  }
  Observation process(const std::array<double, 6>& raw) {
    Observation out; double sum = 0, weighted = 0;
    for (int i = 0; i < 6; ++i) {
      values[i] = clamp((raw[i] - black[i]) / (white[i] - black[i]), 0, 1);
      sum += values[i]; weighted += values[i] * (1.0 - 2.0 * i / 5.0);
    }
    const auto range = std::minmax_element(values.begin(), values.end());
    if (sum > 0.4 && (*range.second - *range.first > 0.25 || *range.first > 0.65)) {
      out.flags |= LINE; out.error = weighted / sum;
    }
    bool center = (out.flags & LINE) && (values[2] > 0.60 || values[3] > 0.60);
    if (center) out.flags |= STRAIGHT;
    const bool both_center = (out.flags & LINE) && values[2] > 0.60 && values[3] > 0.60;
    if (values[0] > 0.60 && both_center) out.flags |= LEFT;
    if (values[5] > 0.60 && both_center) out.flags |= RIGHT;
    bool wide = true; for (double v : values) wide = wide && v > 0.65;
    if (wide) out.flags |= WIDE;
    return out;
  }
};

struct Snapshot {
  uint32_t magic = 0x4d5a3032, version = 2, bytes = 0;
  Graph graph{}; Route route{};
  int finish_node = -1;
  uint32_t crc = 0;
};
inline uint32_t crc32(const void* data, size_t size) {
  uint32_t crc = 0xffffffffu; auto p = static_cast<const uint8_t*>(data);
  for (size_t i = 0; i < size; ++i) {
    crc ^= p[i]; for (int j = 0; j < 8; ++j) crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320u : 0);
  }
  return ~crc;
}

class Controller {
public:
  Config config{}; Graph graph{}; Route route{};
  Phase phase = Phase::READY_DRY; Motion motion = Motion::TRACK; Fault fault = Fault::NONE;
  bool led = false, shortest_certified = false;
  int restarts = 0, current_node = -1, finish_node = -1, replay_index = 0;
  ReplayDiagnostic replay_diagnostic{};
  double dry_elapsed = 0, actual_elapsed = 0;
  explicit Controller(Config c = {}) : config(c) { if (!c.valid()) fail(Fault::INPUT); }
  bool running() const { return phase == Phase::DRY || phase == Phase::ACTUAL; }
  Pose local(Pose p) const {
    const double dx = p.x - origin.x, dy = p.y - origin.y;
    return {std::cos(origin.yaw) * dx + std::sin(origin.yaw) * dy,
            -std::sin(origin.yaw) * dx + std::cos(origin.yaw) * dy, wrap(p.yaw - origin.yaw)};
  }
  bool start(double now, Pose world_pose) {
    if (!std::isfinite(now) || !finite(world_pose) || !config.valid()) { fail(Fault::INPUT); return false; }
    tick(now);
    if (phase == Phase::READY_DRY) {
      graph = Graph{}; route = Route{}; origin = world_pose; match_start = phase_start = now;
      current_node = graph.observe(0, 0, 1, config.node_tolerance);
      last_node = current_node; outgoing = heading = 0;
      phase = Phase::DRY; led = false; reset_motion(now, {}); return true;
    }
    if (phase == Phase::WAIT_ACTUAL) {
      if (route.count < 2) return false;
      if (!has_match) match_start = now;
      origin = world_pose; phase_start = now; phase = Phase::ACTUAL; replay_index = 0;
      last_node = current_node = 0; heading = outgoing = graph.direction_to(0, route.nodes[1]);
      led = false; reset_motion(now, {}); return true;
    }
    if (phase == Phase::RESTART_WAIT && resume_phase == Phase::ACTUAL) {
      // Actual restarts are from START. The map and both timers stay intact.
      origin = world_pose; phase = resume_phase; replay_index = 0;
      last_node = current_node = 0; heading = outgoing = graph.direction_to(0, route.nodes[1]);
      led = false; reset_motion(now, {}); return true;
    }
    // A dry restart has no visible checkpoint identifier. Relocalization must be
    // established autonomously from a distinctive observed exit pattern below.
    return false;
  }
  bool restart(double now) {
    tick(now);
    if ((!running() && phase != Phase::FAULT) || restarts >= 3 || !std::isfinite(now)) return false;
    if (phase == Phase::FAULT && !has_match) return false;
    resume_phase = last_running_phase;
    if (running()) resume_phase = phase;
    ++restarts; phase = Phase::RESTART_WAIT; fault = Fault::NONE; led = false;
    tick_timers(now); return true;
  }
  bool relocalize(unsigned features, Pose world_pose, double now) {
    tick(now);
    if (phase != Phase::RESTART_WAIT || resume_phase != Phase::DRY || !finite(world_pose) || (features & ~31u)) return false;
    // Search all learned nodes/orientations. Ambiguous signatures leave motors
    // stopped; the operator never supplies a checkpoint ID or map coordinates.
    uint8_t relative = uint8_t(1u << 2);
    if (features & STRAIGHT) relative |= 1;
    if (features & LEFT) relative |= 2;
    if (features & RIGHT) relative |= 8;
    int node = -1, direction = -1, matches = 0;
    for (int i = 0; i < graph.count; ++i) for (int h = 0; h < 4; ++h) {
      uint8_t ports = 0; for (int d = 0; d < 4; ++d) if (relative & (1u << d)) ports |= uint8_t(1u << ((h + d) % 4));
      if (ports == graph.nodes[i].ports) { node = i; direction = h; ++matches; }
    }
    if (matches != 1) { fault = Fault::RELOCALIZATION; return false; }
    const double yaw = wrap(world_pose.yaw - direction * PI / 2);
    const Node &n = graph.nodes[node];
    origin = {world_pose.x - std::cos(yaw) * n.x + std::sin(yaw) * n.y,
              world_pose.y - std::sin(yaw) * n.x - std::cos(yaw) * n.y, yaw};
    current_node = last_node = node; heading = direction; phase = Phase::DRY; fault = Fault::NONE;
    reset_motion(now, {n.x, n.y, direction * PI / 2});
    choose(now, local(world_pose)); return true;
  }
  void stale() { if (running()) fail(Fault::STALE); }
  void stop() { if (running()) fail(Fault::INPUT); }
  // Adapter clocks advance even when no new camera frame is available.
  void tick(double now) {
    if (!std::isfinite(now) || (has_match && now < last_update)) { fail(Fault::INPUT); return; }
    tick_timers(now);
  }
  Command update(double now, Pose world_pose, Observation obs) {
    if (!std::isfinite(now) || !finite(world_pose) || !std::isfinite(obs.error) || std::abs(obs.error) > 1.01 || (obs.flags & ~31u)) {
      fail(Fault::INPUT); return {};
    }
    tick_timers(now);
    if (!running()) return {};
    has_match = true; last_running_phase = phase;
    if (now < last_update) { fail(Fault::INPUT); return {}; }
    const double dt = clamp(now - last_update, 0.001, 0.1); last_update = now;
    Pose p = local(world_pose);
    const double speed = phase == Phase::ACTUAL ? config.actual_speed : config.dry_speed;
    const bool line = obs.flags & LINE;
    const bool branch = obs.flags & (LEFT | RIGHT | WIDE);
    // A glimpse of plain tape while the array is still sweeping across the old
    // junction is not enough to arm its successor. Require centered tracking
    // and aligned heading; this also covers an as-yet unmeasured outgoing edge.
    if ((motion == Motion::TRACK || motion == Motion::CLEAR) && line && !branch &&
        std::abs(obs.error) < 0.20 && std::abs(wrap(target_yaw - p.yaw)) < config.heading_tolerance)
      junction_armed = true;
    if (motion == Motion::TRACK || motion == Motion::CLEAR) {
      // On a very short learned edge, the forward sensor can already be past
      // the next junction after a U-turn. Arrive from our own measured map and
      // odometry instead of requiring a junction that the sensor cannot see.
      const Node &previous = graph.nodes[last_node];
      const int target = previous.neighbor[outgoing];
      if (target >= 0 && previous.length[outgoing] < config.sensor_offset + config.clear_distance + config.line_width) {
        const Node &n = graph.nodes[target];
        if (travel(p, {n.x, n.y, 0}) < 0.006 && travel(p, node_anchor) > 0.015) {
          if (arrive(p, n.ports)) choose(now, p);
          return {};
        }
      }
    }
    if (motion == Motion::TURN || motion == Motion::REACQUIRE) {
      if (now - action_start > config.turn_timeout) { fail(Fault::TURN_TIMEOUT); return {}; }
      if (now - action_start < config.turn_brake_seconds) return {};
      const double angle = wrap(target_yaw - p.yaw);
      if (std::abs(angle) > config.heading_tolerance)
        return limited(0, clamp(config.turn_gain * angle, -config.turn_maximum_rate, config.turn_maximum_rate));
      motion = Motion::REACQUIRE;
      if (line && !(obs.flags & WIDE) && std::abs(obs.error) < 0.55) {
        motion = Motion::CLEAR; anchor = p; reset_pid();
      } else return limited(0, clamp(2.0 * angle + (obs.error >= 0 ? 0.15 : -0.15), -0.3, 0.3));
    }
    if (motion == Motion::CLEAR) {
      // A short edge can put the next junction under the forward sensor before
      // the axle travels clear_distance. Arm only after seeing ordinary tape;
      // this rejects the old junction without blindly skipping the next one.
      const Node &previous = graph.nodes[last_node];
      // A rendered/physical sensor can briefly see the old junction again
      // during line reacquisition. On a known long edge its successor cannot
      // yet be under the forward array. Keep clearing; short edges retain
      // immediate detection because their next junction really can be nearby.
      const bool known_long_edge = previous.neighbor[outgoing] >= 0 &&
          previous.length[outgoing] > config.sensor_offset + config.clear_distance + config.line_width;
      const bool clearing_old_junction = known_long_edge && travel(p, anchor) < config.clear_distance;
      if (branch && junction_armed && !clearing_old_junction) { begin_probe(now, p, obs, false); return {}; }
      if (travel(p, anchor) < config.clear_distance) return line ? follow(obs.error, dt, speed * 0.75) : limited(speed * 0.5, 3.0 * wrap(target_yaw - p.yaw));
      motion = Motion::TRACK; reset_pid();
    }
    if (motion == Motion::PROBE) {
      // At a dead end leave room for the swept wheel/support envelope during
      // the pivot. Going to the tape endpoint can drop a wheel off the board.
      // Terminal-node positions are consequently conservative.
      const double probe_distance = dead_probe ? std::max(0.0, config.sensor_offset - config.wheel_separation / 2 - config.line_width)
                                              : config.sensor_offset + config.line_width / 2;
      if (now - action_start > 2 + 2 * probe_distance / std::max(speed * config.probe_speed_ratio, 0.001)) {
        fail(Fault::LINE_LOST); return {}; // encoder/drive stall or invalid landmark
      }
      if (obs.flags & LEFT) seen_left = true;
      if (obs.flags & RIGHT) seen_right = true;
      if (obs.flags & WIDE) { if (!white_tracking) { white_anchor = p; white_tracking = true; } }
      else white_tracking = false;
      if (white_tracking && travel(p, white_anchor) >= config.finish_distance &&
          travel(p, anchor) >= config.sensor_offset + config.line_width / 2) { finish(now, p); return {}; }
      if (travel(p, anchor) < probe_distance) {
        return limited(speed * config.probe_speed_ratio, 3.0 * wrap(heading * PI / 2 - p.yaw));
      }
      uint8_t ports = uint8_t(1u << opposite(heading));
      if (seen_left) ports |= uint8_t(1u << ((heading + 1) % 4));
      if (seen_right) ports |= uint8_t(1u << ((heading + 3) % 4));
      if (line && !dead_probe) ports |= uint8_t(1u << heading);
      if (!arrive(p, ports)) return {};
      choose(now, p); return {}; // One tick at zero allows the command mixer to settle.
    }
    if (motion == Motion::RECOVER) {
      if (line) { motion = Motion::TRACK; reset_pid(); }
      else if (now - action_start > config.loss_timeout) { fail(Fault::LINE_LOST); return {}; }
      else return limited(0, last_error >= 0 ? 0.35 : -0.35);
    }
    if (branch && junction_armed) {
      begin_probe(now, p, obs, false); return limited(speed * config.probe_speed_ratio, 0);
    }
    if (!line) {
      if (lost_since < 0) lost_since = now;
      if (now - lost_since < 0.08) return limited(speed * 0.35, 0);
      if (std::abs(last_error) < 0.25 && travel(p, node_anchor) > config.clear_distance) {
        begin_probe(now, p, obs, true); return limited(speed * 0.4, 0);
      }
      motion = Motion::RECOVER; action_start = now; return {};
    }
    lost_since = -1;
    return follow(obs.error, dt, speed);
  }
  Snapshot snapshot() const {
    Snapshot out{}; write_snapshot(out); return out;
  }
  void write_snapshot(Snapshot& out) const {
    // Deterministic padding and caller-owned storage avoid a large ESP32 stack
    // temporary. This format is local to one compiler/target, not a wire format.
    std::memset(static_cast<void*>(&out), 0, sizeof(out));
    out.magic = 0x4d5a3032; out.version = 2; out.bytes = sizeof(Snapshot);
    out.graph.count = graph.count;
    for (int i = 0; i < graph.count; ++i) {
      const Node &source = graph.nodes[i]; Node &dest = out.graph.nodes[i];
      dest.x = source.x; dest.y = source.y; dest.ports = source.ports;
      dest.neighbor = source.neighbor; dest.length = source.length; dest.traversals = source.traversals;
    }
    out.route.nodes = route.nodes; out.route.count = route.count; out.route.distance = route.distance;
    out.finish_node = finish_node;
    out.crc = crc32(&out, offsetof(Snapshot, crc));
  }
  bool restore_route(const Snapshot &s) {
    if (s.magic != 0x4d5a3032 || s.version != 2 || s.bytes != sizeof(Snapshot) ||
        s.crc != crc32(&s, offsetof(Snapshot, crc)) || s.graph.count < 2 || s.graph.count > MAX_NODES ||
        s.route.count < 2 || s.route.count > s.graph.count || s.finish_node < 0 || s.finish_node >= s.graph.count) return false;
    for (int i = 0; i < s.graph.count; ++i) {
      const Node &n = s.graph.nodes[i];
      if (!std::isfinite(n.x) || !std::isfinite(n.y) || (n.ports & ~15u)) return false;
      for (int d = 0; d < 4; ++d) {
        if (n.neighbor[d] < -1) return false;
        if (n.neighbor[d] < 0) continue;
        int v = n.neighbor[d];
        if (v == i || v >= s.graph.count || !(n.ports & (1u << d)) || !std::isfinite(n.length[d]) || n.length[d] <= 0 ||
            s.graph.nodes[v].neighbor[opposite(d)] != i || s.graph.nodes[v].length[opposite(d)] != n.length[d]) return false;
      }
    }
    double route_length = 0;
    for (int i = 0; i < s.route.count; ++i) {
      if (s.route.nodes[i] < 0 || s.route.nodes[i] >= s.graph.count) return false;
      if (i) {
        int d = s.graph.direction_to(s.route.nodes[i - 1], s.route.nodes[i]);
        if (d < 0) return false;
        route_length += s.graph.nodes[s.route.nodes[i - 1]].length[d];
      }
    }
    if (s.route.nodes[0] != 0 || s.route.nodes[s.route.count - 1] != s.finish_node) return false;
    Route verified = s.graph.shortest(0, s.finish_node);
    if (!std::isfinite(s.route.distance) || std::abs(verified.distance - s.route.distance) > 1e-8 ||
        std::abs(route_length - s.route.distance) > 1e-8) return false;
    graph = s.graph; route = s.route; finish_node = s.finish_node;
    // Loading a saved route never resurrects a match clock after power loss.
    // Rehearsal/offline import is explicit; the competition adapter disallows it.
    phase = Phase::WAIT_ACTUAL; shortest_certified = graph.fully_explored(); return true;
  }
  double match_elapsed(double now) const {
    // Logging and shutdown after completion must not inflate the match time.
    const double end = phase == Phase::COMPLETED ? phase_start + actual_elapsed : now;
    return has_match ? std::max(0.0, end - match_start) : 0;
  }
private:
  Pose origin{}, anchor{}, white_anchor{}, node_anchor{};
  double match_start = 0, phase_start = 0, last_update = 0, action_start = 0, lost_since = -1;
  double target_yaw = 0, integral = 0, last_error = 0, derivative = 0;
  bool seen_left = false, seen_right = false, dead_probe = false, white_tracking = false, has_match = false, junction_armed = false;
  int heading = 0, outgoing = 0, last_node = -1;
  Phase resume_phase = Phase::DRY, last_running_phase = Phase::DRY;
  static bool finite(Pose p) { return std::isfinite(p.x) && std::isfinite(p.y) && std::isfinite(p.yaw); }
  static double travel(Pose a, Pose b) { return std::hypot(a.x - b.x, a.y - b.y); }
  void fail(Fault f) { fault = f; if (running()) last_running_phase = phase; phase = Phase::FAULT; }
  void reset_pid() { integral = last_error = derivative = 0; }
  void reset_motion(double now, Pose p) {
    replay_diagnostic = {};
    has_match = true; motion = Motion::TRACK; last_update = action_start = now;
    node_anchor = anchor = p; lost_since = -1; white_tracking = false;
    junction_armed = false;
    target_yaw = heading * PI / 2; reset_pid();
  }
  void tick_timers(double now) {
    if (!has_match) return;
    const Phase active = phase == Phase::RESTART_WAIT ? resume_phase : (phase == Phase::FAULT ? last_running_phase : phase);
    if (active == Phase::DRY) dry_elapsed = now - phase_start;
    if (active == Phase::ACTUAL) actual_elapsed = now - phase_start;
    if (phase != Phase::COMPLETED && phase != Phase::READY_DRY &&
        (now - match_start >= config.match_limit || (active == Phase::ACTUAL && actual_elapsed >= config.actual_limit))) phase = Phase::TIMEOUT;
  }
  Command limited(double v, double w) const {
    // Saturate WHEEL speeds together, preserving curvature. Independent v/w
    // limits would allow a turning wheel to exceed its physical speed limit.
    double left = v - w * config.wheel_separation / 2;
    double right = v + w * config.wheel_separation / 2;
    double peak = std::max(std::abs(left), std::abs(right));
    double scale = peak > config.wheel_max ? config.wheel_max / peak : 1;
    return {v * scale, w * scale};
  }
  Command follow(double error, double dt, double speed) {
    // Positive error means tape is to the robot's LEFT; positive yaw turns left.
    integral = clamp(integral + error * dt, -0.5, 0.5);
    derivative = 0.8 * derivative + 0.2 * (error - last_error) / dt; last_error = error;
    double omega = config.kp * error + config.ki * integral + config.kd * derivative;
    return limited(speed / (1 + 0.8 * std::abs(omega)), clamp(omega, -1.5, 1.5));
  }
  void begin_probe(double now, Pose p, Observation obs, bool dead) {
    motion = Motion::PROBE; action_start = now; anchor = p; heading = cardinal(p.yaw);
    junction_armed = false;
    seen_left = obs.flags & LEFT; seen_right = obs.flags & RIGHT; dead_probe = dead;
    white_tracking = obs.flags & WIDE; white_anchor = p; reset_pid();
  }
  bool arrive(Pose& p, uint8_t ports) {
    if (phase == Phase::ACTUAL) {
      // Replay localizes from the next learned junction's exit signature and
      // edge distance. Do not invent new nodes from accumulated encoder drift.
      const int next = replay_index + 1;
      if (next >= route.count) { fail(Fault::REPLAY_MISMATCH); return false; }
      const int expected = route.nodes[next];
      const Node &node = graph.nodes[expected];
      const double length = graph.nodes[last_node].length[outgoing];
      replay_diagnostic = {expected, ports, node.ports, 0, travel(p, node_anchor), length};
      if (graph.nodes[last_node].neighbor[outgoing] != expected) replay_diagnostic.failed_checks |= 1;
      if (ports != node.ports) replay_diagnostic.failed_checks |= 2;
      if (std::abs(replay_diagnostic.observed_distance - length) > config.node_tolerance + 0.10 * length)
        replay_diagnostic.failed_checks |= 4;
      if (replay_diagnostic.failed_checks) {
        fail(Fault::REPLAY_MISMATCH); return false;
      }
      // Correct translational odometry at a matched landmark; IMU heading is
      // unchanged. This uses only our learned map and current onboard inputs.
      const double dx = p.x - node.x, dy = p.y - node.y;
      origin.x += std::cos(origin.yaw) * dx - std::sin(origin.yaw) * dy;
      origin.y += std::sin(origin.yaw) * dx + std::cos(origin.yaw) * dy;
      p.x = node.x; p.y = node.y;
      current_node = last_node = expected; node_anchor = p;
      return true;
    }
    int node = graph.observe(p.x, p.y, ports, config.node_tolerance);
    if (node < 0) { fail(node == -3 ? Fault::MAP_CAPACITY : Fault::MAP_CONFLICT); return false; }
    if (last_node >= 0 && node != last_node && !graph.connect(last_node, outgoing, node,
        travel(p, {graph.nodes[last_node].x, graph.nodes[last_node].y, 0}))) { fail(Fault::MAP_CONFLICT); return false; }
    current_node = last_node = node; node_anchor = p;
    return true;
  }
  void choose(double now, Pose p) {
    int direction = -1;
    if (phase == Phase::ACTUAL) {
      if (replay_index + 1 < route.count && current_node == route.nodes[replay_index + 1]) ++replay_index;
      if (current_node != route.nodes[replay_index] || replay_index + 1 >= route.count) { fail(Fault::REPLAY_MISMATCH); return; }
      direction = graph.direction_to(current_node, route.nodes[replay_index + 1]);
    } else {
      // Explore unknown ports first. If a cycle closes, route to the nearest
      // remaining frontier through known edges instead of wall-following forever.
      const int order[] = {(heading + 1) % 4, heading, (heading + 3) % 4, opposite(heading)};
      for (int d : order) if ((graph.nodes[current_node].ports & (1u << d)) && graph.nodes[current_node].neighbor[d] < 0) { direction = d; break; }
      if (direction < 0) {
        Route best; best.distance = std::numeric_limits<double>::infinity();
        for (int i = 0; i < graph.count; ++i) if (graph.frontier(i)) {
          Route candidate = graph.shortest(current_node, i);
          if (candidate.count > 1 && candidate.distance < best.distance) best = candidate;
        }
        if (best.count > 1) direction = graph.direction_to(current_node, best.nodes[1]);
      }
    }
    if (direction < 0) { fail(Fault::REPLAY_MISMATCH); return; }
    outgoing = direction; target_yaw = direction * PI / 2;
    junction_armed = false;
    action_start = now; anchor = p; reset_pid();
    motion = std::abs(wrap(target_yaw - p.yaw)) < config.heading_tolerance ? Motion::CLEAR : Motion::TURN;
  }
  void finish(double now, Pose p) {
    if (phase == Phase::DRY) {
      if (!arrive(p, uint8_t(1u << opposite(heading)))) return;
      finish_node = current_node; route = graph.shortest(0, finish_node);
      if (route.count < 2) { fail(Fault::MAP_CONFLICT); return; }
      shortest_certified = graph.fully_explored(); dry_elapsed = now - phase_start;
      phase = Phase::WAIT_ACTUAL; led = true;
    } else {
      if (replay_index + 1 != route.count - 1 || !arrive(p, uint8_t(1u << opposite(heading)))) {
        fail(Fault::REPLAY_MISMATCH); return;
      }
      ++replay_index;
      actual_elapsed = now - phase_start; phase = Phase::COMPLETED; led = true;
    }
  }
};
} // namespace meshmerize
