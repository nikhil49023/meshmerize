# Project documentation

This workspace contains a ROS 2 Jazzy / Gazebo Harmonic software prototype and
standalone ESP32 firmware for a six-sensor white-line maze robot. The shared
C++ controller implements dry exploration and learned-route actual replay.
The supplied STEP assembly is preserved alongside a separate adjustable chassis
study for the team's reported 60 RPM motors and 67 × 20 mm wheels.

**Current status, 8 October 2026:** the software builds and has recorded passing
tests and matches, but the latest GUI actual run failed with `REPLAY_MISMATCH`
after a successful 176.738 s dry run. Physical commissioning is pending. The
mission firmware still needs a verified raw-L298 driver backend and measured
hardware configuration. This documentation describes implemented behavior and
remaining work; it does not certify competition readiness.

## Read in this order

| Guide | What it answers |
|---|---|
| [Setup and operations](SETUP_AND_OPERATIONS.md) | Fresh-machine prerequisites, clone, build, smoke/full match commands, parameter selection and troubleshooting |
| [Complete simulation](END_TO_END_SIMULATION.md) | Exact ROS node locations, automatic dry/replacement/actual sequence, manual control, topics, services, bags and measured logs |
| [Architecture and algorithm](ARCHITECTURE_AND_ALGORITHM.md) | Shared C++ controller, adapters, reflectance, line PID, junctions, graph exploration, Dijkstra, replay validation, finish, clocks and storage |
| [Hardware and firmware](HARDWARE_AND_FIRMWARE.md) | Component inventory, mission/bench pin maps, power, encoder calibration, firmware commands and missing physical integration |
| [Bench test and prototype](BENCH_TEST_AND_PROTOTYPE.md) | Lab measurement sequence, circuit drawing, bounded L298 diagnostic tests, measurement sheets and printed fit trials |
| [Current hardware-aware chassis](HARDWARE_AWARE_CHASSIS.md) | One-piece skeleton with dedicated L298N, ESP32, battery and optional-board seats; labelled front/back, motor cradles, rear caster and front IR supports |
| [Printed chassis design](CHASSIS_DESIGN.md) | Photo-based component layout, adjustable sensor concept and measurements for fitted printable mounts |
| [Validation and limitations](VALIDATION_AND_LIMITATIONS.md) | Recorded checks, successful and failed matches, 60 RPM timing math, scoring assumptions and release gates |
| [Performance improvement plan](PERFORMANCE_IMPROVEMENT_PLAN.md) | Prioritized work for Hyderabad with available motors, measurement-driven tuning and conditional time targets |
| [Development and maintenance](DEVELOPMENT_AND_MAINTENANCE.md) | Source ownership, configuration changes, targeted tests, experiments, evidence handling and Git publishing |
| [Workspace structure](WORKSPACE_STRUCTURE.md) | ROS package placement, resource installation and preserved-file relocation |

The earlier [controller and commissioning guide](CONTROLLER_AND_FIRMWARE.md)
adds implementation details and the original hardware checklist. The
[master plan](TECHFEST_MESHMERIZE_MASTER_PLAN.md) is planning/reference material;
use the architecture and validation guides for current behavior and evidence.

## Evidence and reference material

| Material | Purpose |
|---|---|
| [Latest GUI failure summary](../reports/matches/20261008-210919-307877/SUMMARY.md) | Dry 176.738 s; actual stopped at 32.018 s; replay distance mismatch retained |
| [Preparation implementation report](../reports/tonight/IMPLEMENTATION.md) | Index of build/test logs, controlled experiments, prototype assets and remaining lab work |
| [Earlier controller validation](../reports/controller_validation/VALIDATION.md) | Historical baseline and links to original evidence; not the latest run status |
| [Event readiness assessment](../reports/event_readiness/2026-10-08/ASSESSMENT.md) | Comparison against the supplied requirements and unresolved readiness gaps |
| [Supplied rulebook](reference/Meshemerize_Problem_Statement_compressed.pdf) | Event rules and reference maze drawing; confirm organizer updates before entry |
| [Video comparison](../reports/video_comparison/1XNoyT62jkc/COMPARISON.md) | What can and cannot be inferred from the cited 2025 demonstration |
| [Bench circuit drawing](bench_wiring.svg) | Separate diagnostic target wiring; not an interchangeable mission schematic |
| [Adjustable prototype source](../src/meshmerize_description/models/hardware_prototype/README.md) | Study dimensions, OpenSCAD usage and fit prerequisites |
| [Robot model and manifest](../src/meshmerize_description/models/meshmerize_bot/) | Imported CAD, SDF sensors/dynamics and dimensional reference |

Each new full match records its own configuration snapshots, hashes, CSV/JSONL,
bag, route and summary under `reports/matches/`. The locally generated `latest`
pointer is a convenience, not a portable evidence identifier. Refer to a dated
directory when comparing or sharing results.

## Scope and licensing

The controller uses deterministic sensing, feedback and graph search. PyTorch
is optional for PC-side research or perception experiments and is not a runtime
dependency. Standard PyTorch is not an ESP32 Arduino execution target; any
embedded learned model would need a separate deployment and validation effort.

The repository is private and package manifests currently declare
`Proprietary`. No open-source license is granted by publication to this remote.
The imported CAD, rulebook and cited media retain their original rights and
provenance. Build products and downloaded third-party inspection caches remain
local; checked project evidence and reference assets are retained.
