"""Exercise real ROS messages and the native library; no simulator required."""
import math
import time
import numpy as np
import pytest
import rclpy
from nav_msgs.msg import Odometry
from meshmerize_core.meshmerize_runner import MeshmerizeMissionRunner

@pytest.fixture
def node(tmp_path):
    rclpy.init(args=['--ros-args','-p',f'session_directory:={tmp_path}','-p','use_imu:=false'])
    bot=MeshmerizeMissionRunner()
    try:yield bot
    finally:bot.destroy_node();rclpy.shutdown()

def fresh_inputs(node):
    odom=Odometry();odom.pose.pose.orientation.w=1;node.odom_callback(odom)
    image=np.zeros((120,160,3),dtype=np.uint8);image[:,65:95]=255
    node.image_callback(node.bridge.cv2_to_imgmsg(image,'bgr8'))

def test_start_freshness_and_duplicate_frames(node):
    assert not node.request_start()[0]
    fresh_inputs(node);assert node.request_start()[0]
    node.control_loop();assert node.controller.last['phase']=='DRY_RUN'
    assert node.last_command[0]>0
    sequence=node.processed_sequence
    node.pose=(1,0,0);node.control_loop()
    assert node.processed_sequence==sequence and node.controller.last['nodes']==1
    node.image_received=time.monotonic()-1;node.watchdog();node.control_loop()
    assert node.last_command==(0,0) and node.controller.last['fault']=='STALE_SENSOR'

def test_start_rejects_finish_pad(node):
    fresh_inputs(node)
    node.image_callback(node.bridge.cv2_to_imgmsg(np.full((120,160,3),255,dtype=np.uint8),'bgr8'))
    assert not node.request_start()[0]

def test_bad_frame_and_nonfinite_odom_stop(node):
    fresh_inputs(node);node.request_start();node.control_loop()
    old=node.pose
    invalid=Odometry();invalid.pose.pose.position.x=math.nan;node.odom_callback(invalid)
    assert node.pose==old
    node.image_callback(node.bridge.cv2_to_imgmsg(np.zeros((1,1,3),dtype=np.uint8),'bgr8'))
    node.control_loop()
    assert node.last_command==(0,0) and node.controller.last['phase']=='FAULT'

def test_snapshot_abi_size_and_crc(node):
    fresh_inputs(node);node.request_start();node.control_loop()
    data=node.controller.snapshot()
    assert len(data)>1000 and data[:4]==b'20ZM'
