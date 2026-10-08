// Narrow C ABI lets rclpy call the exact controller compiled into the firmware.
#include "meshmerize_controller/controller.hpp"
#include <new>
using namespace meshmerize;
extern "C" {
void* maze_create(const double* v) {
  Config c;
  if (v) { c.kp=v[0]; c.ki=v[1]; c.kd=v[2]; c.dry_speed=v[3]; c.actual_speed=v[4];
    c.wheel_max=v[5]; c.wheel_separation=v[6]; c.sensor_offset=v[7]; c.line_width=v[8];
    c.node_tolerance=v[9]; c.finish_distance=v[10]; c.clear_distance=v[11]; }
  return new (std::nothrow) Controller(c);
}
void maze_destroy(void* h) { delete static_cast<Controller*>(h); }
// Separate setter preserves the original twelve-double create ABI.
int maze_configure_motion(void* h,double probe,double gain,double rate,double brake) {
  auto* c=static_cast<Controller*>(h);
  if(c->phase!=Phase::READY_DRY) return 0;
  Config proposed=c->config;
  proposed.probe_speed_ratio=probe; proposed.turn_gain=gain;
  proposed.turn_maximum_rate=rate; proposed.turn_brake_seconds=brake;
  if(!proposed.valid()) return 0;
  c->config=proposed; return 1;
}
int maze_start(void* h,double now,double x,double y,double yaw) { return static_cast<Controller*>(h)->start(now,{x,y,yaw}); }
int maze_restart(void* h,double now) { return static_cast<Controller*>(h)->restart(now); }
int maze_relocalize(void* h,unsigned flags,double now,double x,double y,double yaw) { return static_cast<Controller*>(h)->relocalize(flags,{x,y,yaw},now); }
void maze_stale(void* h) { static_cast<Controller*>(h)->stale(); }
void maze_stop(void* h) { static_cast<Controller*>(h)->stop(); }
void telemetry(Controller* c, double now, Command cmd, double* out) {
  out[0]=cmd.linear;out[1]=cmd.angular;out[2]=int(c->phase);out[3]=int(c->motion);
  out[4]=int(c->fault);out[5]=c->led;out[6]=c->graph.count;out[7]=c->current_node;
  out[8]=c->replay_index;out[9]=c->route.distance;out[10]=c->shortest_certified;
  out[11]=c->dry_elapsed;out[12]=c->actual_elapsed;out[13]=c->restarts;out[14]=c->match_elapsed(now);
}
void maze_tick(void* h,double now,double* out) {
  auto* c=static_cast<Controller*>(h); c->tick(now); telemetry(c,now,{},out);
}
void maze_update(void* h,double now,double x,double y,double yaw,double error,unsigned flags,double* out) {
  auto* c=static_cast<Controller*>(h); Command cmd=c->update(now,{x,y,yaw},{error,flags});
  telemetry(c,now,cmd,out);
}
int maze_node(void* h,int index,double* out) {
  auto* c=static_cast<Controller*>(h);if(index<0||index>=c->graph.count)return 0;
  const Node &n=c->graph.nodes[index];out[0]=n.x;out[1]=n.y;out[2]=n.ports;
  for(int d=0;d<4;++d){out[3+d]=n.neighbor[d];out[7+d]=n.length[d];}return 1;
}
int maze_route_node(void* h,int index) {auto* c=static_cast<Controller*>(h);return index>=0&&index<c->route.count?c->route.nodes[index]:-1;}
void maze_replay_diagnostics(void* h,double* out) {
  const auto &d=static_cast<Controller*>(h)->replay_diagnostic;
  out[0]=d.expected_node;out[1]=d.observed_ports;out[2]=d.expected_ports;
  out[3]=d.failed_checks;out[4]=d.observed_distance;out[5]=d.expected_distance;
}
int maze_snapshot(void* h,void* output,int capacity) {
  if(capacity<int(sizeof(Snapshot)))return int(sizeof(Snapshot));
  Snapshot s=static_cast<Controller*>(h)->snapshot();std::memcpy(output,&s,sizeof(s));return int(sizeof(s));
}
int maze_restore(void* h,const void* data,int size) {
  if(size!=int(sizeof(Snapshot)))return 0;
  Snapshot s;
  std::memcpy(&s,data,sizeof(s));
  return static_cast<Controller*>(h)->restore_route(s);
}
}
