#!/usr/bin/env python3
"""
High-Rate PID Line Follower & Junction Pivot Controller
Computes linear and angular velocities (v, omega) for differential drive line tracking.
Includes dynamic curve throttling and deterministic 90°/180° pivot maneuvers.
"""

import time
import math

class LinePIDController:
    """
    Differential drive controller combining continuous PID line tracking and open-loop discrete pivots.
    
    Control Modes:
    1. FOLLOWING: Continuously regulates angular velocity (omega) based on line centroid error,
       while dynamically throttling forward speed (v) on curves to avoid tire slip.
    2. TURNING_LEFT / TURNING_RIGHT: Executes open-loop 90° in-place pivot maneuvers at junctions.
    3. UTURN: Executes open-loop 180° in-place turnaround when encountering dead ends.
    4. STOPPED: Commands zero velocity.
    """

    def __init__(self, kp=1.6, ki=0.01, kd=0.35, v_nominal=0.15, v_max=0.30):
        """
        :param kp: Proportional gain (corrects instantaneous heading offset)
        :param ki: Integral gain (eliminates steady-state drift on straight paths)
        :param kd: Derivative gain (dampens rapid oscillations / overshoot)
        :param v_nominal: Base forward cruising velocity on straight lines (m/s)
        :param v_max: Upper speed limit cap (m/s)
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.v_nominal = v_nominal
        self.v_max = v_max
        
        # State variables for PID integration and differentiation
        self.integral = 0.0
        self.last_error = 0.0
        self.last_time = time.time()
        
        # Maneuver state machine states:
        # "FOLLOWING", "TURNING_LEFT", "TURNING_RIGHT", "UTURN", "STOPPED"
        self.state = "FOLLOWING"
        self.maneuver_start_time = 0.0
        self.maneuver_duration = 0.0

    def reset_pid(self):
        """Resets the integrator and differentiator state when transitioning between states."""
        self.integral = 0.0
        self.last_error = 0.0
        self.last_time = time.time()

    def compute_following(self, error):
        """
        Computes (linear_velocity, angular_velocity) using weighted PID.
        :param error: Normalized lateral error [-1.0 (far right) to +1.0 (far left)]
        :return: (v, omega) where v in m/s, omega in rad/s
        """
        now = time.time()
        dt = max(1e-4, now - self.last_time)
        self.last_time = now

        # 1. Integral term with anti-windup clamping [-1.0, 1.0] to prevent integrator windup
        self.integral += error * dt
        self.integral = max(-1.0, min(1.0, self.integral))

        # 2. Numerical derivative (finite difference)
        derivative = (error - self.last_error) / dt
        self.last_error = error

        # 3. PID control law for angular yaw velocity:
        # omega = Kp * e(t) + Ki * int(e(t)dt) + Kd * de(t)/dt
        omega = (self.kp * error) + (self.ki * self.integral) + (self.kd * derivative)
        # Saturated angular velocity limit (+- 3.5 rad/s)
        omega = max(-3.5, min(3.5, omega))

        # 4. Dynamic velocity throttling:
        # Non-linear speed attenuation when entering tight turns or recovering from large heading errors:
        # v = v_nominal / (1.0 + alpha * |omega|)
        v = self.v_nominal / (1.0 + 1.2 * abs(omega))
        # Ensure forward velocity stays within safe physical limits [0.04 m/s, v_max]
        v = max(0.04, min(self.v_max, v))

        return v, omega

    def start_pivot(self, maneuver_type, duration=0.85):
        """
        Initiates an open-loop in-place pivot maneuver:
        - "TURNING_LEFT": 90° CCW turn (left branch)
        - "TURNING_RIGHT": 90° CW turn (right branch)
        - "UTURN": 180° turn (dead end turnaround)
        :param maneuver_type: String identifier of maneuver
        :param duration: Base duration in seconds for 90-degree turn
        """
        self.state = maneuver_type
        self.maneuver_start_time = time.time()
        # A 180° turnaround requires ~1.8x the duration of a 90° pivot
        if maneuver_type == "UTURN":
            self.maneuver_duration = duration * 1.8
        else:
            self.maneuver_duration = duration
        self.reset_pid()

    def update(self, error, landmark):
        """
        Main execution tick called every cycle:
        Evaluates the active maneuver timer or executes PID tracking.
        :return: (linear_velocity v, angular_velocity omega, is_maneuvering_flag)
        """
        now = time.time()
        if self.state == "STOPPED":
            return 0.0, 0.0, False

        # --- Active In-Place Pivot Maneuvers ---
        if self.state == "TURNING_LEFT":
            elapsed = now - self.maneuver_start_time
            if elapsed < self.maneuver_duration:
                # Pivot CCW in place (v=0.02 m/s creeping forward, omega=+2.2 rad/s)
                return 0.02, 2.2, True
            else:
                # Maneuver complete: transition back to closed-loop line following
                self.state = "FOLLOWING"
                self.reset_pid()
                v, omega = self.compute_following(error)
                return v, omega, False

        elif self.state == "TURNING_RIGHT":
            elapsed = now - self.maneuver_start_time
            if elapsed < self.maneuver_duration:
                # Pivot CW in place (v=0.02 m/s creeping forward, omega=-2.2 rad/s)
                return 0.02, -2.2, True
            else:
                # Maneuver complete: transition back to closed-loop line following
                self.state = "FOLLOWING"
                self.reset_pid()
                v, omega = self.compute_following(error)
                return v, omega, False

        elif self.state == "UTURN":
            elapsed = now - self.maneuver_start_time
            if elapsed < self.maneuver_duration:
                # 180° U-turn in place (v=0.01 m/s, omega=+2.4 rad/s CCW)
                return 0.01, 2.4, True
            else:
                # Maneuver complete: resume following the reverse branch
                self.state = "FOLLOWING"
                self.reset_pid()
                v, omega = self.compute_following(error)
                return v, omega, False

        else: # Standard "FOLLOWING" mode
            v, omega = self.compute_following(error)
            return v, omega, False
