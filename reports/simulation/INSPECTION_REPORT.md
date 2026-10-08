# Meshmerize fixes and verification

Verified 2026-10-07 using Gazebo Harmonic 8.11.0, ROS 2 Jazzy and Blender 5.2. The arena/launcher defects and basic robot bring-up defects are repaired. Autonomous tracking and maze solving are next-phase work.

## Findings resolved

| Original finding | Resolution |
|---|---|
| OBJ floor stood vertically in Gazebo | Z-up mesh with +Z normal, 2.30×2.30 m in XY at Z=0. Corrected Gazebo render confirms alignment. |
| Most texture paths were about 24 mm wide | Rebuilt from 30 mm metric strips. Raster samples are 29.761 or 30.322 mm, within one 0.562 mm pixel of the exact geometry. |
| Residual marks and inconsistent drawing scale | Clean metric training topology with no checkpoint circles or text. Exact arena/strip/finish sizes; ambiguous illustrated positions explicitly treated as nominal training choices. |
| Tape was texture only | 34 disjoint white contact patches, 38 complementary black patches, support slab below them. Tape top at +0.2 mm; separate configurable friction. |
| Border visuals and contacts differed in height | Rails are disabled because they are not specified in the rules. Optional enabled rails use the same dimensions for visuals and contacts. |
| Two Blender scripts produced conflicting exports | One manifest drives GLB/preview. The compatibility rendering entry point calls the same implementation. Gazebo OBJ/SDF are generated independently of Blender's default export axes. |
| Launcher required prior ROS sourcing | Launcher sources the installed setup, checks Gazebo, establishes resource/SDF paths, and resolves the workspace from its own location. |
| World did not include the robot | Existing draft included at the metric start pose, facing into the branch. |
| Draft wheel axes used the rotated child frame | Axes explicitly expressed as +Y in `base_link`. Forward-motion test passes. |
| Empty footprint link added default dynamic mass | Replaced with a frame. Only body, wheels and caster contribute link inertias. |
| Camera looked through the sensor wing | Diagnostic camera moved ahead of the wing; rendered image contains a clear white line and black background. |
| Draft speed limit was 1.5 m/s with 60 RPM motors | Nominal limit is 0.1068 m/s for the current 34 mm wheel prototype. Measured hardware dimensions will replace assumptions. |
| LED was always emissive | Emission off at startup. Event-controlled finish illumination remains controller work. |

## Checks passed

- Arena, robot and world pass `gz sdf -k` with local model resources.
- Generated surfaces cover exactly 2300×2300 mm, without overlapping surface patches. Tape and black-floor contact tops align with their respective visuals.
- Finish rectangle is exactly 400×400 mm in the metric definition. All white paths and the finish form one connected image component.
- Floor OBJ is horizontal, full-size and faces upward. Albedo, roughness and flat-normal maps are 4096×4096. GLB and Blender preview have been regenerated.
- A headless run of 5001 physics steps completed through the actual launcher in an isolated transport partition.
- Broadcast camera produced a 1920×1080 image. Robot camera produced a 160×120 image with distinct line/background contrast.
- At a commanded 0.08 m/s, 401 ground-truth odometry samples show 0.234 m of forward travel west along START. Lateral drift was below 0.001 mm; model-origin height varied by approximately 0.045 mm. These are ideal simulation results, not hardware accuracy claims.
- Launcher also completed a 100-step headless run from `/tmp` in a fresh shell without manual ROS sourcing.
- Shell syntax and Python compilation checks passed.

Measured runtime data: [verification_results.json](verification_results.json). Renderer messages: [gazebo_verification.log](gazebo_verification.log). EGL/DRI warnings persist on this system, but both cameras produced valid frames. No frame-rate or GPU performance benchmark is claimed.

## Visual evidence

- Before repairs: [gazebo_actual_world.png](gazebo_actual_world.png).
- After repairs, actual Gazebo camera: [gazebo_fixed_world.png](gazebo_fixed_world.png).
- Robot's diagnostic camera: [gazebo_downward_camera.png](gazebo_downward_camera.png).
- Matching Blender arena preview: [arena_photorealistic_render.png](arena_photorealistic_render.png).

## Remaining limitations

The nominal maze preserves the sample topology; some positions are simplified because the PDF drawing is not to scale. It is not an exact organizer CAD model or the competition layout. Tape thickness, friction, roughness and lighting require real measurements. Contact coefficients are configured, but tire traction and tape-edge responses have not been calibrated. The robot uses an ideal velocity controller rather than motor voltage/torque/battery physics.

The current robot is an unmeasured 34 mm wheel prototype with a diagnostic RGB camera. It does not yet expose six RLS-06 readings, encoder counts to the controller, physical IR response, START/CALIBRATE behavior, controlled finish LED, line-following firmware, graph exploration, shortest-path replay or referee scoring. Those deliverables and their acceptance gates are specified in [the phase plan](../../docs/TECHFEST_MESHMERIZE_MASTER_PLAN.md).

No existing user Gazebo process was stopped or restarted. Verification used a separate partition and cleaned up only the processes it created. An already-open GUI will need to reload the world to display the repaired assets and robot.

## Reproduce

From the project directory:

```bash
python3 src/meshmerize_simulation/scripts/build_arena.py
blender --background --factory-startup --python src/meshmerize_simulation/scripts/create_arena_blender.py
python3 src/meshmerize_simulation/scripts/verify_simulation.py --gazebo
./scripts/build_workspace.sh
./launch_sim.sh
```

The Python generator does not need Blender. The Blender command exports GLB and a preview; append `-- --no-render` to skip rendering. Rebuild and re-export after changing the metric layout. Verification writes evidence to this directory and leaves the user's simulator partition alone.

## Workspace relocation

Assets and evidence were relocated on 2026-10-07 into the package layout documented in [the workspace README](../../README.md). The inspection findings above describe the original arena validation. Updated paths are used in the reproduction commands. Subsequent migration checks are recorded in [the workspace validation report](../workspace/VALIDATION.md).
