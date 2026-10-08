"""
Top-level launch file for the complete Meshmerize system.
Combines Gazebo Harmonic simulation, ROS-Gazebo bridge, and autonomous mission runner.
"""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    """Includes both the simulation stack and the autonomy stack concurrently."""
    # Locate the bringup package launch directory
    launch_dir = Path(get_package_share_directory('meshmerize_bringup')) / 'launch'
    
    return LaunchDescription([
        # 1. Start Gazebo Harmonic with the meshmerize world and robot models
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(launch_dir / 'simulation.launch.py'))
        ),
        # 2. Start ros_gz_bridge and the Meshmerize autonomous mission runner
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(launch_dir / 'autonomy.launch.py'))
        ),
    ])
