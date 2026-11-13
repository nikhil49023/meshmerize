#!/usr/bin/env python3
"""Hardware-In-The-Loop (HIL) Digital Twin Simulation Runner for Meshmerize Robot.

Injects synthetic 6-sensor reflectance frames derived from metric arena geometry
into the physical ESP32 over serial. Measures real physical motor and encoder response,
verifies motor directions, and characterises deadband and maze traversal timing.
"""
import argparse
import glob
import json
import math
import os
from pathlib import Path
import random
import sys
import time
import serial

# Try importing ArenaOracle from meshmerize_simulation
REPO_ROOT = Path(__file__).resolve().parents[3]
SIM_SCRIPTS = REPO_ROOT / "src/meshmerize_simulation/scripts"
if str(SIM_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SIM_SCRIPTS))

try:
    from arena_oracle import ArenaOracle
except ImportError:
    ArenaOracle = None


def find_serial_port(requested=None):
    if requested and os.path.exists(requested):
        return requested
    ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
    return ports[0] if ports else None


def sample_observation(arena, pose, offset=0.110, noise_std=0.015, rng=None):
    """Sample finite footprints across 6-channel sensor span."""
    x, y, yaw = pose
    cos_yaw, sin_yaw = math.cos(yaw), math.sin(yaw)
    readings = []
    for index in range(6):
        lateral = 0.03075 * (1.0 - 2.0 * index / 5.0)
        px = x + cos_yaw * offset - sin_yaw * lateral
        py = y + sin_yaw * offset + cos_yaw * lateral
        # Sample 3x3 footprint
        val = sum(arena.white((px + dx, py + dy))
                  for dx in (-0.0015, 0, 0.0015)
                  for dy in (-0.0015, 0, 0.0015)) / 9.0
        if rng and noise_std > 0:
            val += rng.gauss(0, noise_std)
        readings.append(max(0.0, min(1.0, val)))
    return readings


def reflectance_to_adc(norm_values, black_adc=4000.0, white_adc=150.0):
    """Convert normalized [0=dark, 1=white] to raw analog ADC counts."""
    # When white (norm=1), ADC = white_adc (low ~150)
    # When black (norm=0), ADC = black_adc (high ~4000)
    return [int(black_adc - v * (black_adc - white_adc)) for v in norm_values]


PHASE_NAMES = {
    0: "READY_DRY", 1: "DRY_RUN", 2: "WAIT_ACTUAL", 3: "ACTUAL_RUN",
    4: "COMPLETED", 5: "RESTART_WAIT", 6: "FAULT", 7: "TIMEOUT"
}

MOTION_NAMES = {
    0: "TRACK", 1: "PROBE", 2: "TURN", 3: "REACQUIRE", 4: "CLEAR", 5: "RECOVER"
}


def run_hil(ser, layout_path, duration_max=180.0, dt=0.025, mode="full"):
    if ArenaOracle is None:
        print("[!] Error: arena_oracle module not found. Check PYTHONPATH.")
        return False

    with open(layout_path) as f:
        layout = json.load(f)

    arena = ArenaOracle(layout)
    rng = random.Random(42)
    pose = [*arena.start, arena.heading]
    separation = 0.1534  # wheel separation (m)

    print("\n" + "=" * 80)
    print(f"      HARDWARE-IN-THE-LOOP (HIL) DIGITAL TWIN BENCHMARK [{mode.upper()}]")
    print("=" * 80)
    print(" Target: ESP32 running native meshmerize::Controller brain")
    print(" Motors: Physical L298N outputs active (wheels elevated)")
    print(" Feedback: Live optical encoder interrupts streaming via USB")
    print("-" * 80)

    # Initial handshakes: inject start position reading before START command
    norm_vals = sample_observation(arena, pose, offset=0.110, noise_std=0.0, rng=rng)
    raw_adc = reflectance_to_adc(norm_vals)
    ser.reset_input_buffer()
    ser.write(b'\nRESET_ENC\n')
    time.sleep(0.05)
    ser.write(f"HIL {raw_adc[0]} {raw_adc[1]} {raw_adc[2]} {raw_adc[3]} {raw_adc[4]} {raw_adc[5]}\n".encode('ascii'))
    time.sleep(0.05)
    ser.write(b'START\n')
    ser.flush()

    start_wall = time.time()
    last_print = 0
    step = 0
    max_steps = int(duration_max / dt)
    if mode == "micro":
        max_steps = min(max_steps, int(15.0 / dt))

    left_ticks_history = []
    right_ticks_history = []
    phase_events = []
    current_phase = -1

    try:
        for step in range(max_steps):
            now_sim = step * dt

            # 1. Sample virtual arena sensor
            norm_vals = sample_observation(arena, pose, offset=0.110, noise_std=0.015, rng=rng)
            raw_adc = reflectance_to_adc(norm_vals)

            # 2. Inject HIL frame to ESP32
            cmd_frame = f"HIL {raw_adc[0]} {raw_adc[1]} {raw_adc[2]} {raw_adc[3]} {raw_adc[4]} {raw_adc[5]}\n"
            ser.write(cmd_frame.encode('ascii'))
            ser.flush()

            # 3. Read freshest telemetry from ESP32
            telem = {}
            start_r = time.time()
            while time.time() - start_r < 0.035:
                if ser.in_waiting:
                    line = ser.readline().decode('utf-8', errors='replace').strip()
                    if '{"kind":"telemetry"' in line:
                        try:
                            telem = json.loads(line[line.find('{'):])
                        except Exception:
                            pass
                elif telem:
                    break
                else:
                    time.sleep(0.002)

            phase = telem.get("phase", current_phase)
            motion = telem.get("motion", 0)
            cmd = telem.get("cmd", [0.0, 0.0])
            duty = telem.get("duty", [0.0, 0.0])
            enc = telem.get("enc", [0, 0])
            nodes = telem.get("nodes", 0)

            if phase != current_phase:
                p_name = PHASE_NAMES.get(phase, str(phase))
                phase_events.append({"time": round(now_sim, 2), "phase": p_name, "step": step})
                print(f"\n >>> [PHASE EVENT @ {now_sim:5.1f}s] Switched to: {p_name}")
                current_phase = phase

            left_ticks_history.append(enc[0])
            right_ticks_history.append(enc[1])

            # 4. Advance virtual kinematic plant
            linear, angular = cmd[0], cmd[1]
            if linear != 0 or angular != 0:
                mid_yaw = pose[2] + angular * dt / 2.0
                pose[0] += linear * dt * math.cos(mid_yaw)
                pose[1] += linear * dt * math.sin(mid_yaw)
                pose[2] = math.atan2(math.sin(pose[2] + angular * dt), math.cos(pose[2] + angular * dt))

            # 5. Live progress display (every 0.2s)
            wall_now = time.time()
            if wall_now - last_print >= 0.25:
                p_str = PHASE_NAMES.get(phase, "?")
                m_str = MOTION_NAMES.get(motion, "?")
                print(f" [{now_sim:5.1f}s] Phase: {p_str:<11s} | Motion: {m_str:<8s} | Duty: L={duty[0]:+0.2f} R={duty[1]:+0.2f} | Encoders: L={enc[0]:<4d} R={enc[1]:<4d} | Nodes: {nodes:<2d}")
                last_print = wall_now

            # Handler reset between dry run and actual run
            if phase == 2:  # WAIT_ACTUAL
                print("\n [!] DRY RUN COMPLETE! Auto-starting ACTUAL SPEED RUN in 2 seconds...")
                time.sleep(2.0)
                pose = [*arena.start, arena.heading]
                ser.write(b'START\n')
                ser.flush()

            if phase == 4:  # COMPLETED
                print(f"\n [✓] MAZE COMPLETED! Target reached successfully in {now_sim:.1f}s sim time!")
                break
            if phase in (6, 7):  # FAULT or TIMEOUT
                print(f"\n [!] Controller faulted or timed out at {now_sim:.1f}s.")
                break

            # Sleep to match real-time pace
            time.sleep(dt * 0.9)

    except KeyboardInterrupt:
        print("\n [!] Test interrupted by user.")
    finally:
        ser.write(b'\nSTOP\n')
        ser.flush()

    total_wall = time.time() - start_wall
    l_tot = left_ticks_history[-1] if left_ticks_history else 0
    r_tot = right_ticks_history[-1] if right_ticks_history else 0

    print("\n" + "=" * 80)
    print("                    HIL BENCHMARK RESULTS")
    print("=" * 80)
    print(f" Total Elapsed:       {total_wall:.1f} seconds")
    print(f" Left Encoder Ticks:  {l_tot} ticks ({l_tot/20.0:.1f} wheel revs)")
    print(f" Right Encoder Ticks: {r_tot} ticks ({r_tot/20.0:.1f} wheel revs)")

    # Motor balance and direction audit
    l_dir_ok = l_tot > 0
    r_dir_ok = r_tot > 0
    balance_ratio = (min(l_tot, r_tot) / max(l_tot, r_tot)) if (l_tot > 0 and r_tot > 0) else 0.0

    print(f" Left Motor Forward:  {'PASS (Moving)' if l_dir_ok else 'NO TICKS DETECTED'}")
    print(f" Right Motor Forward: {'PASS (Moving)' if r_dir_ok else 'NO TICKS DETECTED'}")
    print(f" Drive Wheel Balance: {balance_ratio*100:.1f}% symmetry")
    print("-" * 80)

    # Save artifact report
    rep_dir = REPO_ROOT / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    rep_path = rep_dir / "hil_test_report.json"
    report_data = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "mode": mode,
        "wall_seconds": round(total_wall, 2),
        "left_ticks": l_tot,
        "right_ticks": r_tot,
        "balance_ratio": round(balance_ratio, 3),
        "phase_events": phase_events,
        "left_motor_ok": l_dir_ok,
        "right_motor_ok": r_dir_ok,
    }
    rep_path.write_text(json.dumps(report_data, indent=2))
    print(f" Report saved: {rep_path}\n")
    return True


def main():
    parser = argparse.ArgumentParser(description="Meshmerize HIL Simulation Runner")
    parser.add_argument("--port", default=None, help="Serial port (auto-detected if omitted)")
    parser.add_argument("--mode", choices=["micro", "full"], default="micro",
                        help="Run micro-benchmark (15s) or full 28-node arena")
    parser.add_argument("--layout", default=str(REPO_ROOT / "src/meshmerize_simulation/config/arena_layout.json"))
    args = parser.parse_args()

    port = find_serial_port(args.port)
    if not port:
        print("[!] No ESP32 serial port detected (/dev/ttyUSB* or /dev/ttyACM*).")
        print("    Please check the USB connection between laptop and ESP32.")
        sys.exit(1)

    print(f"[+] Opening serial port {port} at 115200 baud...")
    ser = serial.Serial()
    ser.port = port
    ser.baudrate = 115200
    ser.timeout = 0.1
    ser.dtr = False
    ser.rts = False
    try:
        ser.open()
        time.sleep(0.4)
    except Exception as e:
        print(f"[!] Failed to open {port}: {e}")
        sys.exit(1)

    try:
        run_hil(ser, args.layout, mode=args.mode)
    finally:
        ser.close()


if __name__ == "__main__":
    main()
