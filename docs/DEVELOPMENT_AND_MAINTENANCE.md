# Development, maintenance and evidence

This workspace is a prototype under active commissioning. Start with
[architecture](ARCHITECTURE_AND_ALGORITHM.md) and
[validation status](VALIDATION_AND_LIMITATIONS.md) before making performance
claims or promoting an experimental profile.

## Where changes belong

| Change | Owning location |
|---|---|
| Portable navigation/sensing/graph contracts | `src/meshmerize_controller/include/meshmerize_controller/` |
| Python-facing native ABI | `src/meshmerize_controller/src/controller_api.cpp` and `src/meshmerize_core/meshmerize_core/native_controller.py` |
| ROS mission adaptation, perception, odometry | `src/meshmerize_core/meshmerize_core/`; executable registration in `setup.py` |
| Physical IO, firmware constants, bench policy/tools | `src/meshmerize_firmware/` |
| Robot SDF, imported CAD and separate prototype layout | `src/meshmerize_description/models/` |
| Arena, referee, match recording and experiment tools | `src/meshmerize_simulation/` |
| Launch composition, ROS parameters and bridge mappings | `src/meshmerize_bringup/launch/` and `config/` |
| Documentation, measurements and helper commands | `docs/`, `reports/`, `scripts/` respectively |

Keep installed-resource rules in package CMake/setup files. Use the ament index
for runtime asset/library paths. Do not add the workspace root to `PYTHONPATH`,
copy logic into a second navigation implementation or use arena-oracle data in
the mission. See [workspace ownership rules](WORKSPACE_STRUCTURE.md).

## Configuration and hardware consistency

The default ROS profile is
[mission.yaml](../src/meshmerize_bringup/config/mission.yaml). The experimental
[tonight candidate](../src/meshmerize_bringup/config/tonight_candidate.yaml)
changes turn feedback gain while keeping the other selected motion values.
The shared `Config` defaults and ESP32 hardware constants are distinct sources;
ROS YAML is not loaded by standalone firmware.

When a physical measurement changes wheel geometry or capability, update the
complete relevant profile: rolling radius/count scale, track, sensor offset,
wheel cap, commanded speeds and simulator geometry/dynamics where represented.
The firmware `configuration()` currently propagates only wheel cap and track
to the shared controller. Its remaining physical configuration wiring and raw
L298 driver adaptation are open work. Do not present changing one radius
constant as a fully calibrated hardware simulation.

Keep measured facts in a dated bench report with instrument, voltage, load and
repeatability. Keep unmeasured assumptions labelled as such. Preserve the
reference CAD model when adding a separate calibrated prototype model.

## Build and verify according to the change

Run from the workspace root:

```bash
./scripts/build_workspace.sh
source scripts/ros_environment.sh
source_workspace_overlay
```

For shared/controller, adapter, recording or bench-policy changes, run the
affected package tests. The current full host set is:

```bash
colcon test --packages-select meshmerize_controller meshmerize_core \
  meshmerize_simulation meshmerize_firmware --python-testing pytest
colcon test-result --verbose
```

The convenience `./scripts/check_controller.sh` combines that test set with a
planar mission fixture. For a separate preserved fixture run, choose a fresh
directory:

```bash
ros2 run meshmerize_simulation verify_controller.py \
  --output-dir reports/controller_validation/my-new-kinematic-run
```

For world/model/sensing/launch changes, inspect static assets and actual Gazebo
camera/motion behavior, then run a complete contact match:

```bash
ros2 run meshmerize_simulation verify_simulation.py --gazebo \
  --output-dir reports/controller_validation/my-new-asset-check
./scripts/run_match.sh --smoke --record-images
./scripts/run_match.sh --record-images \
  --output-dir reports/matches/my-new-contact-run
```

These tools have different output behavior. The full match harness rejects
nonempty output directories. Other tools can reuse/write an existing path;
choose new names to preserve prior evidence.

For shared header or physical firmware changes, compile both firmware targets:

```bash
platformio run -d src/meshmerize_firmware -e esp32dev
platformio run -d src/meshmerize_firmware -e bench_esp32dev
```

Compilation is separate from upload and physical testing. Documentation-only
edits need link/command consistency checks, not another multi-minute simulation.
There is currently no repository CI workflow; the cited checks are local recorded
checks. Do not describe them as GitHub CI results.

## Controlled performance experiments

Change one parameter family at a time and preserve the default baseline.
The existing planar benchmark compares predefined default/probe/turn/combined
variants on explicit scenarios:

```bash
ros2 run meshmerize_simulation benchmark_controller.py --seeds 5 \
  --output-dir reports/experiments/my-new-planar-benchmark
```

The recorded benchmark used five scenarios per variant. The tool accepts
`--seeds` from 1 to 100; these perturbations remain on the selected training
topology, rather than representing independent event mazes. Read its saved
manifest and failures before comparing
timing summaries. Its ideal pose input and unmeasured wheel/noise assumptions
limit transfer to Gazebo and hardware.

Replay must finish reliably before lower elapsed time counts as an improvement.
Compare complete dry and actual phases, completion fraction, false junctions,
replay diagnostics, wheel bounds, turn/reacquire time, off-track observations and
independent finish. Keep failed runs in the report. A fault at 32 s is not a
32 s actual completion. The latest turn-only GUI fault prevents treating the
earlier successful contact comparison as a reliable release.

Use `analyze_match.py` on a dated match directory to attribute sampled time and
driven distance to motion states. Its geometry oracle is offline evaluation,
not part of onboard navigation. Global shortest certification, referee shortest
estimate and learned-graph Dijkstra output are separate claims.

## Evidence, storage and publishing

Each contact run snapshots relevant inputs and SHA-256 hashes and stores a
route/session alongside logs. Those snapshots are the source of truth for that
run, even after active source files change. Historical absolute paths describe
the original host and may not execute on a different clone. MCAP images are
optional; `--no-bag` retains CSV/JSON logging without a bag.

The Git repository keeps checked project reports, CAD/reference assets,
measurement templates and printed study files. It excludes root build/install/
log output, Python/editor caches, the machine-local `latest`/`latest-dry` pointers
and downloaded third-party video/site inspection caches. Do not force-add
credentials, disposable build output or downloads. The largest retained files
are sensor bags; GitHub's individual-file limit still applies to future evidence.

Before publishing an authorized update, inspect changes and verify whitespace
for source/docs while preserving raw logs:

```bash
git status --short --branch
git diff --check -- . ':!reports/**'
git diff --stat
```

Stage the intended project files, commit with the final behavior and validation
in the message, and push the configured branch. Do not force-push to bypass
remote changes. Verify the pushed head and working-tree state:

```bash
git push origin main
git rev-parse HEAD
git ls-remote origin refs/heads/main
git status --short --branch
```

The project currently declares `Proprietary` and uses a private remote. Review
licensing and third-party provenance before changing distribution or visibility.
The imported CAD and supplied rulebook remain reference material, not a grant
of rights or an organizer-approved robot design.

## Next implementation priorities

1. Explain and fix the latest replay landmark/distance mismatch, retaining strict
   validation and repeating full matches on more than one topology.
2. Measure actual motor/encoder/sensor/power capabilities, implement the raw-L298
   mission interface and propagate the complete physical profile.
3. Fit and assemble the chassis using measured component clearances and sensor
   height; validate rolling distance, heading and stop behavior.
4. Complete repeated physical dry/actual trials before raising speed. Check the
   shortest-route and competition-rule gaps independently of harness completion.

The [performance plan](PERFORMANCE_IMPROVEMENT_PLAN.md) gives the deadline-based
work order and conditional 60 RPM targets. Planned fast replay, braking changes
and hardware upgrades remain plans until implemented and measured.
