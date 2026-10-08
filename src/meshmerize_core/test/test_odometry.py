import math
import pytest
from meshmerize_core.odometry import FusedOdometry

def test_gyro_turn_changes_distance_frame():
    fusion=FusedOdometry()
    assert fusion.update((0,0,0),0)==(0,0,0)
    # Wheel yaw slips; an IMU still reports the actual right-angle pivot.
    fusion.update((0,0,.8),math.pi/2)
    pose=fusion.update((.1*math.cos(.8),.1*math.sin(.8),.8),math.pi/2)
    assert abs(pose[0])<1e-8 and abs(pose[1]-.1)<1e-8

def test_wrap_and_invalid_sensor():
    fusion=FusedOdometry();fusion.update((0,0,0),math.pi-.01)
    pose=fusion.update((.1,0,0),-math.pi+.01)
    assert abs(pose[0]+.1)<1e-8 and abs(pose[1])<1e-8
    with pytest.raises(ValueError):fusion.update((math.nan,0,0),0)
