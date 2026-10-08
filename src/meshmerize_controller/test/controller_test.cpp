#include "meshmerize_controller/controller.hpp"
#include <cstdlib>
#include <iostream>
#include <limits>
using namespace meshmerize;
static int checks = 0;
static void require(bool value, const char* message) {
  ++checks;
  if (!value) { std::cerr << "FAIL: " << message << '\n'; std::exit(1); }
}
static void line(Controller& c, double now, double x, unsigned flags = LINE | STRAIGHT) {
  c.update(now, {x, 0, 0}, {0, flags});
}
static void finish_straight(Controller& c, double start) {
  line(c, start + 1, .5);
  line(c, start + 2, 1.0, LINE | LEFT | RIGHT | STRAIGHT | WIDE);
  line(c, start + 3, 1.08, LINE | LEFT | RIGHT | STRAIGHT | WIDE);
  line(c, start + 4, 1.13, LINE | LEFT | RIGHT | STRAIGHT | WIDE);
}
int main() {
  Graph g;
  int a=g.observe(0,0,1,.035), b=g.observe(1,0,2,.035), c=g.observe(1,1,4,.035), d=g.observe(0,1,8,.035);
  require(g.connect(a,0,b,1) && g.connect(b,1,c,1) && g.connect(c,2,d,1) && g.connect(d,3,a,1), "cycle connects reciprocally");
  require(g.observe(.01, .01, 1, .035)==a && g.count==4, "loop closure reuses node");
  require(g.shortest(a,c).count==3 && g.shortest(a,c).distance==2, "weighted shortest path through a loop");
  require(!g.connect(a,0,c,1), "conflicting port is rejected");
  require(g.fully_explored(), "all cycle ports explored");
  g.nodes[b].ports |= 1;
  require(!g.fully_explored(), "unknown exit prevents global shortest certificate");
  Graph ambiguous; ambiguous.observe(0,0,0,.001); ambiguous.observe(.04,0,0,.001);
  require(ambiguous.observe(.02,0,0,.035)==-2, "ambiguous closure stops");
  Graph full; for(int i=0;i<MAX_NODES;++i) full.observe(i,0,0,.035);
  require(full.observe(200,0,0,.035)==-3, "bounded map capacity");

  Reflectance r; r.black.fill(3000); r.white.fill(500);
  require(r.valid(), "inverted ADC polarity supported");
  auto obs=r.process({500,500,500,3000,3000,3000});
  require(obs.error>0 && (obs.flags&LEFT), "white on left produces positive turn");
  r.white[0]=r.black[0]; require(!r.valid(), "uncalibrated channel rejected");

  Controller mission; require(mission.start(10,{5,7,PI}), "dry START");
  // Exercise the arbitrary world origin independently of the straight helper.
  mission.update(11,{4.5,7,PI},{0,LINE|STRAIGHT});
  mission.update(12,{4,7,PI},{0,31});
  mission.update(13,{3.92,7,PI},{0,31});
  require(mission.phase==Phase::DRY, "finish waits until drive axle enters pad");
  mission.update(14,{3.87,7,PI},{0,31});
  require(mission.phase==Phase::WAIT_ACTUAL && mission.led && mission.route.count==2, "dry finish stops and stores route");
  require(mission.dry_elapsed==4 && mission.actual_elapsed==0, "dry and actual clocks independent");
  mission.update(15,{3.85,7,PI},{0,31});
  require(mission.phase==Phase::WAIT_ACTUAL, "same pad cannot complete actual");
  require(mission.start(30,{20,30,0}), "second START uses new local origin");
  mission.update(31,{20.5,30,0},{0,9}); mission.update(32,{21,30,0},{0,31});
  mission.update(33,{21.08,30,0},{0,31}); mission.update(34,{21.13,30,0},{0,31});
  require(mission.phase==Phase::COMPLETED && mission.actual_elapsed==4 && mission.led, "actual route completes after replacement");

  Snapshot saved=mission.snapshot(); Controller restored;
  require(restored.restore_route(saved) && restored.phase==Phase::WAIT_ACTUAL, "CRC route snapshot restores offline");
  saved.graph.nodes[0].x+=1; require(!restored.restore_route(saved), "corrupt snapshot rejected");
  saved=mission.snapshot(); saved.graph.nodes[0].neighbor[0]=-2;
  saved.crc=crc32(&saved,offsetof(Snapshot,crc)); require(!restored.restore_route(saved), "structural corruption rejected even with recomputed CRC");

  Controller cross; cross.start(0,{}); line(cross,1,.5);
  line(cross,2,1,31); line(cross,2.1,1.02,31); line(cross,3,1.13,9);
  require(cross.phase==Phase::DRY && !cross.led && cross.graph.count==2, "30 mm cross is not finish");
  require(cross.motion==Motion::TURN, "left exit explored first");
  auto turning=cross.update(3.1,{1.13,0,0},{0,9});
  require(turning.angular>0 && turning.linear==0, "feedback turn points left");
  cross.update(3.2,{1.13,0,PI/2},{0,9});
  require(cross.motion==Motion::CLEAR, "aligned turn reacquires line");

  Controller timing; timing.start(0,{}); finish_straight(timing,0);
  require(timing.start(100,{}), "actual start allowed inside match budget");
  require(timing.restart(110), "actual restart accepted"); timing.tick(120);
  require(timing.actual_elapsed==20 && timing.match_elapsed(120)==120, "restart placement consumes time");
  require(timing.start(120,{}), "actual restart from START");
  require(timing.restart(121) && timing.start(122,{}), "second restart");
  require(timing.restart(123) && timing.start(124,{}), "third restart");
  require(!timing.restart(125), "fourth restart rejected"); timing.tick(250);
  require(timing.phase==Phase::TIMEOUT && !timing.start(251,{}), "150 second actual limit enforced without sensor frames");
  Controller total; total.start(0,{}); total.stale(); total.tick(330);
  require(total.phase==Phase::TIMEOUT && !total.restart(331), "fault does not pause match budget");
  Controller stale; stale.start(0,{}); stale.stale();
  auto stopped=stale.update(.1,{}, {0,9}); require(stopped.linear==0 && stopped.angular==0 && stale.fault==Fault::STALE, "stale sensor stops motors");
  Controller invalid; invalid.start(0,{}); invalid.update(.1,{}, {std::numeric_limits<double>::quiet_NaN(),9});
  require(invalid.phase==Phase::FAULT, "NaN input rejected");
  Controller limited; limited.start(0,{}); auto cmd=limited.update(.02,{}, {1,LINE});
  require(std::abs(cmd.linear-cmd.angular*limited.config.wheel_separation/2)<=limited.config.wheel_max+1e-9 &&
          std::abs(cmd.linear+cmd.angular*limited.config.wheel_separation/2)<=limited.config.wheel_max+1e-9, "both wheel speeds obey limit");
  std::cout << checks << " controller checks passed\n";
}
