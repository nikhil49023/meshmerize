# Workspace organization

The original project was a loose collection of Python modules and Gazebo files.
It had no ROS package manifests, ament installation or colcon workspace source
tree. It is now a ROS 2 Jazzy workspace with six independently discoverable
packages under `src/`.

## Package boundaries

- `meshmerize_controller` owns the dependency-free shared C++ controller, C ABI
  library and host tests. Both the ROS adapter and ESP32 target use this logic.
- `meshmerize_firmware` owns the standalone PlatformIO ESP32 adapter and measured
  hardware configuration, separate L298 bench target, serial capture tools and
  blank measurement sheets. Firmware build output goes under root `build/`.

- `meshmerize_core` is an `ament_python` package. Python sources belong under
  `meshmerize_core/meshmerize_core/`. `setup.py` registers the mission executable;
  `setup.cfg` installs it under `lib/meshmerize_core` for `ros2 run`.
- `meshmerize_description` owns the robot SDF and its Gazebo model metadata.
  Keep robot meshes and textures inside this model directory as they are added.
  The separate `models/hardware_prototype/` directory holds the adjustable
  OpenSCAD study layout; it does not replace the reference CAD model.
- `meshmerize_simulation` owns arena models, textures, worlds, metric layout
configuration, independent referee, LED system and generation/verification scripts. Runtime assets are
  installed under `share/meshmerize_simulation`.
- `meshmerize_bringup` owns launch files, the bridge topic mappings and mission
  parameters. It composes the other packages and contains no control algorithm.

Dependencies flow from bringup to core and simulation, from core/firmware to
controller, and from simulation to description/core. Core does not import
arena geometry or referee resources. The simulator referee independently
observes ground truth and never supplies a map to the robot.

## Relocation map

| Previous location | Current location |
|---|---|
| `meshmerize_core/*.py` | `src/meshmerize_core/meshmerize_core/*.py` |
| `simulation/models/meshmerize_bot/` | `src/meshmerize_description/models/meshmerize_bot/` |
| `simulation/models/meshmerize_arena/` | `src/meshmerize_simulation/models/meshmerize_arena/` |
| `simulation/worlds/` | `src/meshmerize_simulation/worlds/` |
| `simulation/arena_layout.json` | `src/meshmerize_simulation/config/arena_layout.json` |
| `simulation/*.py` | `src/meshmerize_simulation/scripts/*.py` |
| `simulation/inspection/` | `reports/simulation/` |
| `simulation/arena_photorealistic_render.png` | `reports/simulation/arena_photorealistic_render.png` |
| Root master plan | `docs/TECHFEST_MESHMERIZE_MASTER_PLAN.md` |
| Root PDF and `extracted_images/` | `docs/reference/` |
| Shell launch implementation | `scripts/`, with root compatibility wrappers |

The original files were backed up before migration at
`/mnt/faststorage/maze-before-ros-layout-hguh3qza/`, outside the active workspace.
That directory includes a SHA-256 inventory and the original Python caches.
No new Git repository was initialized.

## Placement rules

1. New ROS packages belong directly under `src/`; do not nest packages.
2. Python nodes belong in the owning package's importable Python module and must
   have a `console_scripts` entry. Helper classes stay ordinary Python modules.
3. Add C++ code only when needed, in its own `ament_cmake` package with `src/`,
   public headers in `include/<package_name>/`, and installed executables.
4. Add custom ROS interfaces in a dedicated interface package when needed;
   do not create empty `msg/`, `srv/` or `action/` directories preemptively.
5. Launch/config files and models must be installed by their package build files.
   Resolve runtime assets through the ament index rather than workspace paths.
6. Package-specific automated tests belong in that package's `test/` directory.
   Keep generated verification output in `reports/`, not beside node code.
7. Build from the workspace root. Source the ROS underlay and `install/local_setup.bash`
   before using `ros2 run` or `ros2 launch`.

The manifests label the existing project as proprietary; this migration does
not grant an open-source license. Update licensing/contact metadata before
distributing the packages.
