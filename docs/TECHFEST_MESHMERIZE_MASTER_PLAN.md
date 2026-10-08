# Meshmerize 2026–27: implementation and next phases

Updated 2026-10-07. Phase 1 arena repairs and basic robot bring-up are implemented. The robot is a simulation prototype; autonomous line following, a calibrated six-channel sensor model and maze solving remain to be built.

The authority for this plan is the supplied [2026–27 problem statement](reference/Meshemerize_Problem_Statement_compressed.pdf). The metric training layout preserves the illustrated branches and loops. It is not the competition map, which the rules say will change. Ambiguous distances in the drawing are documented in [arena_layout.json](../src/meshmerize_simulation/config/arena_layout.json).

## Rules that drive the design

| Requirement | Design consequence |
|---|---|
| Arena 2300×2300 mm; 30 mm white vinyl paths; orthogonal junctions | Metric geometry; train on multiple layouts without preloading coordinates into the bot. |
| Finish is a 400×400 mm white square | Confirm sustained wide-white readings after entering; distinguish a finish from a crossing. |
| Checkpoints carry 25 points each, counted once; no circles are drawn | Keep checkpoint coordinates in the simulation referee only. Visiting every checkpoint is **not mandatory**. |
| Dry run 180 s; actual run 150 s; combined 330 s | Learn a graph during dry run; compute the route before actual run. Dry-run overtime reduces actual-run allowance. |
| At most three restarts across the match; timers keep running | Preserve phase, graph and restart count. Dry restarts are from a checkpoint; actual restarts are from START. |
| One start switch; onboard red finish LED | One START push button serves both runs; optional CALIBRATE button operates only before a run. Power switch is separate. |
| Robot fits 220×220×220 mm; onboard power; ≤24 V between any two points | Verify the entire assembly, wiring and protrusions. |
| Ready-made mechanisms prohibited; ready-made gear assemblies allowed | Build a custom chassis. Salvage motors, wheels, brackets and hardware from the kit; do not claim the assembled 4WD kit is compliant. Purchased chassis plates remain an organizer interpretation. |
| One minute for calibration; code cannot change after deposit | Store calibration onboard and lock it during a run. |
| No laptop nearby; Wi-Fi/Bluetooth devices switched off | ESP32 executes the final controller onboard with radios disabled. ROS/Gazebo are development tools. |

Scoring is `A+B+C+S+L+T-P`: checkpoints `A=25N`, dry completion `B=30`, dry time `C=180-t_dry`, shortest actual path `S=30`, LED `L=5`, actual time `T=150-t_actual` only for a shortest-path completion. Penalties and ambiguous restart placement require the organizers' interpretation; the simulator must not invent penalty values.

## Completed repairs

- Gazebo floor mesh now uses Z-up, spans 2.3×2.3 m and faces upward at Z=0.
- Geometry and 4K textures come from one metric definition. Paths are 30 mm; the finish is 400×400 mm. At 4K, one pixel represents 0.562 mm, so raster widths differ from exact geometry by at most one pixel.
- Tape is raised by a provisional 0.2 mm and has its own collision material. White patches and the black surface partition the floor without stacked contacts at crossings. A support slab lies below them.
- Checkpoint circles and text are absent. Perimeter rails, which are not specified in the rules, are disabled by default; enabling them uses matching visual and collision dimensions.
- OBJ, SDF, GLB and the Blender preview are regenerated consistently. Blender scripts no longer overwrite Gazebo geometry with a different axis convention.
- Launcher establishes the ROS/Gazebo environment and resource paths, including when run outside the workspace.
- Existing robot draft is included at START. Wheel axes explicitly use the chassis frame; the footprint is a frame instead of an empty link with a default inertia. The diagnostic camera is positioned clear of the sensor wing. LED emission is off by default.
- The 34 mm prototype wheels have a nominal 60 RPM speed ceiling of 0.1068 m/s. Wheel diameter, mass, inertia and acceleration still require physical measurements.

Friction (`0.95` floor, `0.68` tape), roughness, tape thickness and lighting are simulation assumptions, not measured properties of the competition arena. Material differences alone do not guarantee a yaw disturbance: forces depend on wheel loading, traction and slip. The current model does not simulate tape peeling, battery voltage, motor torque curves or IR electronics.

## Hardware inventory and remaining parts

Owned: SmartElex RLS-06, BO 60 RPM motors ×10, ESP32 DevModule, ESP32-S3 AI CAM and a 4×AAA holder. Use two matched motors for differential drive. The AI camera is optional; establish six-channel line following first.

| Item | Quantity | Status / selection gate |
|---|---:|---|
| Dual motor driver | 1 | Proposed **Cytron MDD3A**. Check motor rated voltage and stall current before final wiring. |
| Custom chassis and sensor bracket | 1 set | Design around actual wheels, holder and sensor dimensions within the 220 mm box. |
| Drive wheels / motor brackets | 2 each | Reuse kit parts if suitable; measure loaded rolling diameter and axle spacing. |
| Ball caster / low-friction support | 1 | Match wheel-ground height and chassis clearance. |
| Normally open push buttons | 2 | START required; CALIBRATE optional. Only one button starts either run. |
| Main power switch | 1 | Rated for measured startup current. |
| Red LED and series resistor | 1 each | Size resistor for chosen GPIO/LED current. |
| Regulated 5 V electronics supply | 1 | Buck-boost for a 4×AAA pack whose voltage crosses 5 V; size for ESP32 and sensor peak load. |
| AAA cells / charging provision | 4 / as needed | Chemistry, capacity and loaded voltage remain unknown. The holder does not establish current capability. |
| Six analog input conditioning channels | 6 | Usually 12 divider resistors; add filtering as measurements require. Measure RLS output range and keep every ESP32 input within its allowed voltage. |
| Motor suppression and supply decoupling | 1 set | Fit at motors, driver and electronics; select ratings from actual supply/current measurements. |
| Wiring, connectors, perfboard/PCB, fasteners | 1 set | Secure connections for motion; common signal ground. |
| Encoder readers / encoder assemblies | 2 recommended | Kit discs alone do not produce electrical counts. Determine resolution and direction sensing before graph-distance estimates. |

The [MDD3A manufacturer specification](https://my.cytron.io/p-3amp-4v-16v-dc-motor-driver-2-channels) gives 4–16 V motor input, 3 A continuous per channel, 5 A peak and 3.3 V-compatible controls. Its 5 V output is limited to 200 mA; use a separately sized supply for the electronics. This is a proposed choice while motor stall current is unverified. The [RLS-06 manual](https://robu.in/wp-content/uploads/2018/03/USER-MANUAL.pdf) specifies a 4.5–5 V supply and analog/digital outputs; do not directly assume its outputs are safe for ESP32 GPIO.

At 60 RPM, nominal no-load linear speed is `pi × wheel diameter` in metres per second: 34 mm wheels give 0.107 m/s, 65 mm wheels give 0.204 m/s. Loaded speed will be lower. The former 0.8–1.5 m/s targets are removed. Reconsider gearing only after reliable tracking and measured route times.

## Phase 2 — match the robot and sensor to hardware

**First work:** measure wheel diameter/width, axle spacing, chassis envelope, total mass and centre of mass, sensor emitter positions/pitch and mounting height. Record motor voltage, no-load current, startup/stall current from a reliable specification or controlled current-limited measurement, encoder counts and loaded speed. Check AAA voltage sag with both motors accelerating and all electronics active.

**Deliverables:** parameterized robot description; a calibration file with measured values and provenance; motor deadband and speed/acceleration model; six-channel RLS-06 simulation interface. Initially sample six configurable footprints from the diagnostic camera, with white/black normalization, saturation, noise and dropout. This is a reflectance proxy, not a physical IR model. Keep RGB images and six reflectance readings as separate interfaces. Add encoder/joint-state outputs and verify camera sample positions correspond to physical sensor positions.

**Acceptance gate:** model fits the 220 mm box; rests stably; both wheels rotate about their axles; a positive forward command moves forward and opposite commands turn both ways. Simulated unloaded speed follows the selected diameter/RPM. All six readings distinguish line/background at the intended height without chassis occlusion. Bench electronics show no brownouts or ADC overvoltage. Exit this phase before trusting simulation performance.

## Phase 3 — line following and junction handling

**Deliverables:** optional ROS 2 bridge configuration for development; timestamped six-value sensor input; per-channel calibration; weighted line-position estimate; bounded PID steering with integral protection; motor command mixer that respects each wheel's measured maximum speed. Implement the same control/state logic in ESP32 firmware with a small hardware adapter.

Use states for tracking, slowing at a junction, probing exits, turning, reacquiring the line, dead end, line lost, finish confirmation and stopped. Confirm junctions over distance/time; a six-sensor all-white observation alone cannot distinguish a cross from the finish pad. Keep the finish LED off until the confirmed finish event. Ignore calibration/start changes while moving. Loss of valid readings must lead to a bounded recovery and stop.

**Acceptance gate:** ten consecutive straight/corner/T/cross/dead-end trials at a conservative initial speed, with no unintended departure. Demonstrate reacquisition after left/right/U-turns, no false finish at a crossing and LED activation on the finish pad. Publish lateral-error, loss and turn-time distributions; raise speed only after passing. Initial target is ±5 mm on straight tape, subject to measured sensor pitch; no unmeasured high-speed turn deadline is imposed.

## Phase 4 — exploration and shortest-path replay

**Deliverables:** dry-run exploration using DFS/Trémaux-style edge bookkeeping; a graph containing exits, heading, measured edge lengths and traversal state; loop closure using heading/odometry and consistency checks. Repeated-looking junctions require uncertainty handling, not unconditional merging. Add encoders before relying on travel time alone for node identity.

Use Dijkstra on the measured distance-weighted graph. Simple L/S/R/B sequence reduction is insufficient for a maze with cycles. Compute the shortest route in the learned graph; claim a globally shortest competition route only if exploration has covered, or ruled out, the relevant alternatives. Maintain an explicit distinction between a valid route and a proven shortest route. If the time budget prevents sufficient exploration, report that limit rather than claiming optimality.

Persist graph, calibration, phase and selected route with integrity checking. One START button begins DRY for a fresh session and ACTUAL after a successful dry run; actual-run restarts retain the learned map. Never preload the training layout or referee checkpoint coordinates into firmware. Resetting pose after a dry restart must handle uncertain checkpoint location without manual map input.

**Acceptance gate:** solve previously unseen tree and cyclic layouts, including repeated junction patterns, dead ends and multiple finish routes. Compare the learned route with an independent test oracle; replay without exploration detours. Complete the sample dry run within 180 s and actual run within 150 s, then test changed layouts. Checkpoint collection is a score tradeoff, not a completion requirement.

## Phase 5 — referee and repeatable robustness tests

**Deliverables:** independent simulator referee reading ground-truth pose, phase and LED events; once-only checkpoint scoring; dry/actual/shared timers; three-restart limit and unchanged clock during resets. Referee geometry is test-only and cannot be an input to the robot controller. Leave unspecified penalties configurable and documented.

Generate valid orthogonal layouts and separate perturbation cases for illumination, sensor noise, motor imbalance, friction, battery sag and tape seams. Vary dimensions within `min(5% of each dimension, 20 mm)`; preserve connectivity and 90° junctions. Do not randomly move individual nodes in a way that creates diagonal paths. Height steps, gaps and peel are separate scenarios, not properties claimed for the baseline world.

**Acceptance gate:** at least 20 seeded layouts including cycles and alternate routes; failures saved with seed, trace and sensor history; timing and scoring checked against hand-computed cases. Test dry overtime, all three restarts, actual reset to START, map preservation and loss of line. Report completion rate and time distributions, not just a successful demonstration.

## Phase 6 — ESP32 integration and competition rehearsal

Build the custom two-wheel chassis, wire MDD3A and conditioned sensor inputs, and bring up the power system with motors disconnected first. Then test each wheel raised, calibrate sensors on real white vinyl, tune at low speed and compare hardware logs with simulation assumptions. Use ADC1 channels where appropriate for the exact ESP32 variant; assign pins after checking board schematics, input-only pins and boot-strapping constraints. ESP32-S3 camera support is a later option.

**Acceptance gate:** untethered dry/actual sequence on changed physical layouts; onboard route retention; one-button starts; visible finish LED; full-size and voltage checks; stable loaded supply; Wi-Fi/Bluetooth disabled; pre-run calibration within one minute. Rehearse restart procedures without feeding map information or reducing the robot's weight.

## Immediate order of work

1. Record hardware measurements and confirm motor voltage/current, wheel diameter and AAA chemistry.
2. Finalize power/driver wiring and the custom chassis dimensions.
3. Implement the six-channel sensor interface and encoder outputs in simulation.
4. Build and validate the line/junction controller before graph exploration.
5. Add learning/replay, referee and robustness tests in that order.

## Rebuild and run

The project is now a standard ROS 2 Jazzy workspace. See [the workspace README](../README.md) for package placement and ROS launch commands. Run the following commands from the workspace root.

All scripts resolve assets relative to their own location. Python dependencies: NumPy and Pillow for generation; OpenCV for verification. Blender is required only for GLB/preview export. Gazebo Harmonic and the installed ROS Jazzy environment are required for runtime checks.

```bash
python3 src/meshmerize_simulation/scripts/build_arena.py
blender --background --factory-startup --python src/meshmerize_simulation/scripts/create_arena_blender.py
python3 src/meshmerize_simulation/scripts/verify_simulation.py --gazebo
./scripts/build_workspace.sh
./launch_sim.sh
```

Use `MAZE_ROS_SETUP=/path/to/setup.bash` for another installation. `./launch_sim.sh -s --headless-rendering --iterations 100` runs a short server session. Set a separate `GZ_PARTITION` when running another simulator alongside the GUI. The verification script uses its own partition and cleans up only its own processes.

Evidence and measured checks are kept in [the verification report](../reports/simulation/INSPECTION_REPORT.md) and [verification_results.json](../reports/simulation/verification_results.json). The [SDFormat frame semantics](https://sdformat.org/tutorials/specification/spec_model_kinematics/) explain why wheel axes are expressed in the chassis frame; [Gazebo's DiffDrive documentation](https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1DiffDrive.html) documents the velocity limits used by the prototype.
