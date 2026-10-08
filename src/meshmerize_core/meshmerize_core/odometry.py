"""Wheel distance plus IMU heading, without arena/world-position information."""
import math

def wrap(angle):return math.atan2(math.sin(angle),math.cos(angle))

class FusedOdometry:
    def __init__(self):
        self.previous=None;self.pose=None;self.last_heading=None

    def update(self,wheel_pose,heading):
        if not all(math.isfinite(v) for v in (*wheel_pose,heading)):
            raise ValueError('Nonfinite odometry')
        if self.previous is None:
            self.pose=[wheel_pose[0],wheel_pose[1],heading]
        else:
            px,py,pyaw=self.previous;x,y,yaw=wheel_pose
            # Project a wheel-odometry increment into its old robot frame,
            # then rotate by measured heading instead of wheel-derived yaw.
            wheel_mid=pyaw+wrap(yaw-pyaw)/2
            distance=(x-px)*math.cos(wheel_mid)+(y-py)*math.sin(wheel_mid)
            imu_mid=self.last_heading+wrap(heading-self.last_heading)/2
            self.pose[0]+=distance*math.cos(imu_mid);self.pose[1]+=distance*math.sin(imu_mid)
            self.pose[2]=heading
        self.previous=wheel_pose;self.last_heading=heading
        return tuple(self.pose)
