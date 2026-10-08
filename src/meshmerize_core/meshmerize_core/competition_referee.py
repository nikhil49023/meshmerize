#!/usr/bin/env python3
"""
Official Techfest Meshmerize Competition Referee & Scoring Engine
Monitors robot telemetry, validates checkpoints, enforces timers, and calculates total score:
Total Score = (A + B + C + S + L + T) - P
"""

import time
import math

class CompetitionReferee:
    """
    Automated judge evaluating compliance with official Techfest 'Meshmerize' rules.
    
    Scoring Formula:
      Total Score = (A + B + C + S + L + T) - P
    
    Components:
      - A: Checkpoint score = 25 pts * (number of checkpoints cleared) [Max: 100 pts]
      - B: Dry Run completion bonus = 30 pts (if end zone reached in dry run)
      - C: Dry Run time bonus = max(0, 180s - t_dry)
      - S: Shortest Path bonus = 30 pts (if actual run uses optimized path)
      - T: Actual Run time bonus = max(0, 150s - t_actual) (awarded if S is valid)
      - L: LED signal bonus = 5 pts (if red LED glows on end zone stop)
      - P: Penalties = deducted for course violations or restarts
    """

    def __init__(self):
        # 4 Official Checkpoint Coordinates located on the arena grid (Gazebo frame, in meters)
        # Radius of 0.15 m defines the activation circle around each checkpoint center
        self.checkpoints = {
            "CP1": {"x": 0.324, "y": 0.874, "radius": 0.15, "visited": False},
            "CP2": {"x": 0.965, "y": 0.215, "radius": 0.15, "visited": False},
            "CP3": {"x": -0.652, "y": 0.115, "radius": 0.15, "visited": False},
            "CP4": {"x": 0.632, "y": -0.088, "radius": 0.15, "visited": False},
        }
        
        # End Zone bounding box (400x400 mm square region in Gazebo frame)
        self.end_zone = {"x_min": -0.65, "x_max": -0.25, "y_min": -0.95, "y_max": -0.55}

        # Scoring state variables
        self.checkpoints_covered = 0
        self.dry_run_completed = False
        self.actual_run_completed = False
        self.shortest_path_verified = False
        self.led_glowing = False
        
        # Run timers and penalty tracking
        self.dry_run_time = 0.0
        self.actual_run_time = 0.0
        self.penalties = 0

    def update_pose(self, x, y, led_status=False):
        """
        Updates robot ground-truth position and checks checkpoint triggers.
        :param x: Current x coordinate in Gazebo world frame (meters)
        :param y: Current y coordinate in Gazebo world frame (meters)
        :param led_status: Boolean state of emulated LED indicator
        """
        # Check proximity to all unvisited checkpoints (25 pts each)
        for name, cp in self.checkpoints.items():
            if not cp["visited"]:
                dist = math.hypot(x - cp["x"], y - cp["y"])
                if dist <= cp["radius"]:
                    cp["visited"] = True
                    self.checkpoints_covered += 1
                    print(f"[REFEREE] ★ CHECKPOINT PASSED: {name} (+25 pts) | Total CPs: {self.checkpoints_covered}/4")

        # Check whether robot has entered the End Zone bounding box
        if (self.end_zone["x_min"] <= x <= self.end_zone["x_max"] and
            self.end_zone["y_min"] <= y <= self.end_zone["y_max"]):
            if led_status:
                self.led_glowing = True

    def record_dry_run_finish(self, duration_sec, led_status):
        """Records metrics at the completion of Stage 1 (Dry Run)."""
        self.dry_run_completed = True
        self.dry_run_time = duration_sec
        self.led_glowing = led_status

    def record_actual_run_finish(self, duration_sec, shortest_path_used):
        """Records metrics at the completion of Stage 2 (Actual Run)."""
        self.actual_run_completed = True
        self.actual_run_time = duration_sec
        self.shortest_path_verified = shortest_path_used

    def generate_scorecard(self):
        """
        Calculates score breakdown according to official competition rules:
        A = 25 * CPs
        B = 30 if dry run complete
        C = 180 - t_dry
        S = 30 if shortest path used
        T = 150 - t_actual (if S is verified)
        L = 5 if LED glowing
        Total = (A + B + C + S + L + T) - P
        :return: (formatted_scorecard_string, total_points_float)
        """
        # A: Checkpoint score (25 pts each up to 100)
        A = self.checkpoints_covered * 25
        # B: Dry run completion bonus
        B = 30 if self.dry_run_completed else 0
        # C: Dry run time bonus (180s allowance)
        C = max(0.0, round(180.0 - self.dry_run_time, 2)) if self.dry_run_completed else 0.0
        # S: Shortest path bonus
        S = 30 if (self.actual_run_completed and self.shortest_path_verified) else 0
        # T: Actual run time bonus (150s allowance)
        T = max(0.0, round(150.0 - self.actual_run_time, 2)) if (self.actual_run_completed and self.shortest_path_verified) else 0.0
        # L: Indicator LED bonus
        L = 5 if self.led_glowing else 0
        # P: Penalties
        P = self.penalties
        
        total = (A + B + C + S + L + T) - P

        card = f"""
======================================================================
         TECHFEST 2026-27 "MESHMERIZE" OFFICIAL SCORECARD
======================================================================
  Checkpoints Covered (A):    {self.checkpoints_covered}/4  x 25 pts  = {A:6.1f} pts
  Dry Run Completed (B):      {'YES' if self.dry_run_completed else 'NO':6}        = {B:6.1f} pts
  Dry Run Time Bonus (C):     ({180.0}s - {self.dry_run_time:5.1f}s)    = {C:6.1f} pts
  Shortest Path Bonus (S):    {'YES' if self.shortest_path_verified else 'NO':6}        = {S:6.1f} pts
  Actual Run Time Bonus (T):  ({150.0}s - {self.actual_run_time:5.1f}s)    = {T:6.1f} pts
  Red LED Indicator (L):      {'GLOW' if self.led_glowing else 'OFF':6}        = {L:6.1f} pts
  Penalties (P):              {P:6}        = -{P:5.1f} pts
----------------------------------------------------------------------
  FINAL COMPETITION SCORE:                      {total:6.1f} / 330.0 pts
======================================================================
"""
        return card, total
