"""
Launch the packaged Gazebo Harmonic world with both robot and arena model resource directories.
Sets up GZ_SIM_RESOURCE_PATH, cleans GTK environment variables, and executes `gz sim`.
"""
import os
from pathlib import Path
import shlex

from ament_index_python.packages import get_package_share_directory, get_package_prefix
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction, Shutdown
from launch.substitutions import LaunchConfiguration


def launch_simulation(context):
    """
    OpaqueFunction callback to configure Gazebo environment dynamically at launch time:
    1. Discovers model directories from meshmerize_description and meshmerize_simulation.
    2. Prepends them to GZ_SIM_RESOURCE_PATH and SDF_PATH so Gazebo resolves relative model URIs.
    3. Unsets conflicting GTK environment variables that can cause GUI rendering crashes.
    4. Launches gz sim with specified CLI flags and SDF world path.
    """
    # Resolve models directories from both owning packages via ament index
    resources = [
        str(Path(get_package_share_directory(name)) / 'models')
        for name in ('meshmerize_description', 'meshmerize_simulation')
    ]
    
    # Clone and augment environment variables
    env = dict(context.environment)
    plugin_path = str(Path(get_package_prefix('meshmerize_simulation')) / 'lib')
    env['GZ_SIM_SYSTEM_PLUGIN_PATH'] = os.pathsep.join([plugin_path] +
        ([env['GZ_SIM_SYSTEM_PLUGIN_PATH']] if env.get('GZ_SIM_SYSTEM_PLUGIN_PATH') else []))
    for name in ('GZ_SIM_RESOURCE_PATH', 'SDF_PATH'):
        env[name] = os.pathsep.join(resources + ([env[name]] if env.get(name) else []))
        
    # Unset GTK backend overrides to ensure Qt/EGL/GUI stability in Gazebo
    for name in ('GTK_PATH', 'GTK_EXE_PREFIX', 'LOCPATH', 'GIO_MODULE_DIR',
                 'GSETTINGS_SCHEMA_DIR', 'GTK_IM_MODULE_FILE', 'GDK_BACKEND'):
        env.pop(name, None)
        
    return [ExecuteProcess(
        cmd=[
            'gz', 'sim',
            *shlex.split(LaunchConfiguration('gz_args').perform(context)),
            LaunchConfiguration('world').perform(context)
        ],
        name='gazebo',
        output='screen',
        env=env,
        # Trigger ROS 2 launch shutdown automatically when Gazebo window is closed
        on_exit=Shutdown(reason='Gazebo exited'),
    )]


def generate_launch_description():
    """Declares arguments for world SDF and Gazebo flags, then yields the process description."""
    # Default world SDF path inside installed package share
    world = Path(get_package_share_directory('meshmerize_simulation')) / 'worlds/meshmerize_world.sdf'
    
    return LaunchDescription([
        # World file argument (allows swapping between full maze, blank arena, or custom worlds)
        DeclareLaunchArgument(
            'world',
            default_value=str(world),
            description='Path to Gazebo SDF world file'
        ),
        # Gazebo CLI arguments (-r = run immediately, -v 3 = verbosity level 3)
        DeclareLaunchArgument(
            'gz_args',
            default_value='-r -v 3',
            description='Gazebo CLI flags (e.g., -r, -s for headless, -v 3)'
        ),
        # Execute dynamic setup function
        OpaqueFunction(function=launch_simulation),
    ])
