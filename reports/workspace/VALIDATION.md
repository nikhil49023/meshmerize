# ROS workspace migration validation

Validated on 2026-10-07 with ROS 2 Jazzy and Gazebo Harmonic.

| Check | Result |
|---|---|
| Source package discovery | Exactly four packages under `src/` |
| Package manifests | All parse and validate; rosdep reports all system dependencies satisfied |
| Workspace build | All four packages build successfully |
| Copied installation | Builds and runs independently of source-relative runtime paths |
| ROS executable discovery | Mission runner plus arena generation/verification tools |
| Launch argument discovery | Simulation, autonomy and combined launch descriptions load |
| Mission node | Installed import, YAML settings, parameter override and teardown pass |
| Combined headless launch | Gazebo, bridge and runner start; command bridge passes a message; all exit cleanly |
| Root compatibility wrappers | Run from `/tmp`; simulation flags and launch arguments forward correctly |
| Arena geometry | Board, tape, finish, model contact geometry and robot spawn checks pass |
| Gazebo sensors and motion | Both cameras produce valid contrasting images; 401 odometry samples pass motion checks |
| Blender helper import | Relocated script resolves its arena assets in Blender |
| Arena generation | Nine model files and the world reproduce byte for byte in an isolated source copy |
| Asset/reference preservation | 46 relocated asset/reference files match original SHA-256 hashes, allowing the updated generator-path comment |

Evidence:

- [Combined launch log](headless_launch.log): finite 2000-step combined mission smoke check.
- [Final workspace build log](workspace_build.log).
- [Copied build log](copied_install_build.log) and [copied runtime log](copied_install_runtime.log).
- [Wrapper launch log](wrapper_launch.log): finite simulator launch from `/tmp`.
- [Geometry and real Gazebo results](simulation/verification_results.json).
- [Gazebo verification log](simulation/gazebo_verification.log).
- [Broadcast camera](simulation/gazebo_fixed_world.png) and [robot camera](simulation/gazebo_downward_camera.png).

The 5001-step simulation check measured about 0.233 m forward motion along START
with valid 1920×1080 broadcast and 160×120 downward images. The original inspection
evidence in `reports/simulation/` remains preserved separately.

These are package, launch and baseline simulation checks, not a full maze-solving
or competition-scoring acceptance test. Existing EGL/DRI renderer warnings persist,
but both sensor streams work. The installed setuptools lacks colcon's legacy
editable capability; Python installation falls back to copying, so Python edits
require rebuilding. Gazebo and launch assets use symlinks in the development build.

The pre-migration backup is `/mnt/faststorage/maze-before-ros-layout-hguh3qza/`.
