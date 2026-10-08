"""Launch the ROS-Gazebo parameter bridge and the Meshmerize autonomy runner against a running simulator."""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    """Generates launch description for ROS gz bridge and mission runner."""
    # Resolve package share directory for configuration YAML files
    share = Path(get_package_share_directory('meshmerize_bringup'))
    
    return LaunchDescription([
        # 1. Declare Launch Arguments:
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use the bridged /clock topic instead of wall time'
        ),
        DeclareLaunchArgument('simulation_autostart', default_value='false',
                              description='Start dry automatically after fresh sensors (simulation only)'),
        DeclareLaunchArgument('referee', default_value='true', description='Run independent simulation score estimate'),
        DeclareLaunchArgument('referee_layout',
            default_value=str(Path(get_package_share_directory('meshmerize_simulation'))/'config/arena_layout.json'),
            description='Independent referee fixture geometry; never given to the mission'),
        DeclareLaunchArgument('session_directory', default_value=str(Path.home()/'.local/state/meshmerize'),
                             description='Directory for observed graph and CRC route snapshots'),
        # Path to mission YAML containing PID gains, nominal velocities, and control rate
        DeclareLaunchArgument(
            'params_file',
            default_value=str(share / 'config/mission.yaml'),
            description='Path to mission parameters YAML file'
        ),
        # Path to bridge YAML defining bidirectional Gazebo Harmonic <-> ROS 2 Jazzy topic mappings
        DeclareLaunchArgument(
            'bridge_config',
            default_value=str(share / 'config/bridge.yaml'),
            description='Path to ros_gz_bridge parameter configuration YAML'
        ),

        # 2. Launch ros_gz_bridge (bridges /cmd_vel, /odom, /meshmerize_bot/downward_camera, /clock)
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='meshmerize_bridge',
            parameters=[{'config_file': LaunchConfiguration('bridge_config')}],
            output='screen',
        ),
        Node(package='meshmerize_simulation', executable='competition_referee.py',
             condition=IfCondition(LaunchConfiguration('referee')),
             parameters=[{'use_sim_time': ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool),
                          'layout_file': LaunchConfiguration('referee_layout')}],
             output='screen'),

        # 3. Launch the mission executive node
        # Node name: 'meshmerize_mission_runner'
        # Package: 'meshmerize_core' -> Executable: 'meshmerize_runner'
        Node(
            package='meshmerize_core',
            executable='meshmerize_runner',
            name='meshmerize_mission_runner',
            parameters=[
                LaunchConfiguration('params_file'),
                {
                    'use_sim_time': ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool),
                    'simulation_autostart': ParameterValue(LaunchConfiguration('simulation_autostart'), value_type=bool),
                    'session_directory': LaunchConfiguration('session_directory'),
                }
            ],
            output='screen',
        ),
    ])
