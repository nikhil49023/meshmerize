#!/usr/bin/env python3
"""Simulator-only scoring estimate using independent ground-truth geometry.

This node never sends geometry to the robot. Shortest-path credit uses the
observed trajectory, not the controller's shortest_certified boolean. A 5%
distance tolerance accommodates discretization/turning; judges remain the
authority for competition scoring, restarts and unspecified penalties.
"""
import json
import math
import signal
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from rclpy.signals import SignalHandlerOptions
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from nav_msgs.msg import Odometry
from std_msgs.msg import Bool, String
from ament_index_python.packages import get_package_share_directory
from arena_oracle import ArenaOracle
from score_rules import score_components

class CompetitionReferee(Node):
    def __init__(self):
        super().__init__('meshmerize_referee')
        default=str(Path(get_package_share_directory('meshmerize_simulation'))/'config/arena_layout.json')
        self.arena=ArenaOracle(json.loads(Path(self.declare_parameter('layout_file',default).value).read_text()))
        self.penalty=self.declare_parameter('judge_penalty',0.0).value
        if self.penalty<0:raise ValueError('Penalty must be nonnegative')
        self.phase='READY_DRY';self.dry_start=self.actual_start=None
        self.dry_time=self.actual_time=None;self.checkpoints=set();self.led=False
        self.distance=0.0;self.previous=None;self.on_track=True;self.started_at_start=False
        self.pose=None;self.match_start=None;self.restarts=0
        qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.publisher=self.create_publisher(String,'/meshmerize/score',qos)
        self.create_subscription(String,'/meshmerize/status',self.status,qos)
        self.create_subscription(Bool,'/meshmerize/finish_led',self.indicator,qos)
        self.create_subscription(Odometry,'/model/meshmerize_bot/odometry',self.position,
                                 QoSProfile(depth=1,reliability=ReliabilityPolicy.BEST_EFFORT))
        self.create_timer(.5,self.publish_score)

    def now(self):return self.get_clock().now().nanoseconds/1e9
    def indicator(self,msg):self.led=msg.data

    def status(self,msg):
        try:state=json.loads(msg.data)
        except (ValueError,TypeError):return
        phase=state.get('phase',self.phase);now=self.now();self.restarts=state.get('restarts',self.restarts)
        if phase=='DRY_RUN' and self.dry_start is None:self.match_start=self.dry_start=now
        if phase=='ACTUAL_RUN' and self.phase!='ACTUAL_RUN':
            if self.actual_start is None:self.actual_start=now
            # A restart discards the interrupted route trace, but not its timer.
            self.distance=0;self.previous=None;self.on_track=True
            self.started_at_start=self.pose is not None and math.dist(self.pose,self.arena.start)<.04
        self.phase=phase

    def position(self,msg):
        p=msg.pose.pose.position;point=(p.x,p.y)
        if not all(math.isfinite(v) for v in point):return
        self.pose=point;now=self.now()
        if self.phase=='DRY_RUN':
            for i,checkpoint in enumerate(self.arena.checkpoints):
                if math.dist(point,checkpoint)<=.030:self.checkpoints.add(i)
        if self.phase in ('DRY_RUN','WAIT_ACTUAL') and self.dry_start is not None:
            if self.arena.inside_finish(point) and self.dry_time is None:self.dry_time=now-self.dry_start
        if self.phase=='ACTUAL_RUN' and self.actual_time is None:
            if self.previous is not None:
                delta=math.dist(point,self.previous)
                if delta>.05:self.on_track=False # teleport or severe sample gap
                self.distance+=delta
            self.previous=point;self.on_track &= self.arena.on_track(point)
        if self.phase in ('ACTUAL_RUN','COMPLETED') and self.actual_start is not None:
            if self.arena.inside_finish(point) and self.actual_time is None:self.actual_time=now-self.actual_start

    def score(self):
        shortest=bool(self.actual_time is not None and self.started_at_start and self.on_track and
                      .95*self.arena.shortest_distance<=self.distance<=1.05*self.arena.shortest_distance)
        dry_done=self.dry_time is not None;actual_done=self.actual_time is not None
        # Clocks originate from observed phase transitions; all restart waiting
        # is included. Credit is withheld when the overall match exceeds 330 s.
        end=self.actual_start+self.actual_time if actual_done else self.now()
        within_budget=self.match_start is not None and end-self.match_start<=330.5
        shortest &= within_budget
        components=score_components(len(self.checkpoints),self.dry_time,self.actual_time,shortest,self.led,self.penalty)
        return {'kind':'simulation estimate','phase':self.phase,**components,
                'checkpoints':sorted(self.checkpoints),'dry_time':self.dry_time,
                'actual_time':self.actual_time,'oracle_distance':self.arena.shortest_distance,'actual_distance':self.distance,
                'shortest_verified_from_ground_truth':shortest,'restarts':self.restarts,
                'on_track':self.on_track,'started_at_start':self.started_at_start,
                'geometry_source':self.arena.layout.get('description','configured fixture')}

    def publish_score(self):self.publisher.publish(String(data=json.dumps(self.score())))

def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    stop_requested=False
    def interrupted(*_):
        nonlocal stop_requested
        stop_requested=True
    for s in (signal.SIGINT,signal.SIGTERM):signal.signal(s,interrupted)
    node=CompetitionReferee()
    try:
        while rclpy.ok() and not stop_requested:rclpy.spin_once(node,timeout_sec=.1)
    except (KeyboardInterrupt,ExternalShutdownException):pass
    finally:
        signal.signal(signal.SIGINT,signal.SIG_IGN)
        signal.signal(signal.SIGTERM,signal.SIG_DFL)
        node.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=='__main__':main()
