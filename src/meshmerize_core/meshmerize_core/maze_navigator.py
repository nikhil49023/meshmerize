#!/usr/bin/env python3
"""
Autonomous Maze Navigator & Graph Solver for Meshmerize
Implements:
1. Stage 1: Dry Run Tremaux / Left-Hand Rule exploration & memory recording
2. Algorithmic Path Optimization: In-memory LSRB string reduction & graph simplification
3. Stage 2: Actual Run high-speed shortest path execution
4. LED Signaling upon End Zone arrival
"""

import time

class MazeNavigator:
    """
    Autonomous maze exploration, path recording, and graph-solving engine.
    
    Architecture & Workflow:
    Stage 1 (DRY RUN):
      - Explores the unknown maze using the Left-Hand Wall Following (Trémaux) heuristic:
        Left ('L') > Straight ('S') > Right ('R') > Back ('B' / U-turn).
      - Every junction choice and dead-end recovery is appended to self.recorded_turns.
    
    Optimization:
      - Upon reaching the End Zone, the recorded sequence is processed by simplify_path().
      - Dead-end loops of the form [Turn, U-turn, Turn] are replaced by equivalent direct moves.
    
    Stage 2 (ACTUAL RUN):
      - Robot re-executes the maze from Start to End using self.optimized_path at maximum speed.
    """

    def __init__(self):
        # Mission stages: "DRY_RUN" -> "OPTIMIZING" -> "ACTUAL_RUN" -> "COMPLETED"
        self.stage = "DRY_RUN"
        
        # Turn sequence storage
        self.recorded_turns = []   # Raw exploratory turn sequence (e.g., ['L', 'B', 'L', 'S', 'R'])
        self.optimized_path = []   # Pruned shortest path sequence without dead ends (e.g., ['S', 'S', 'R'])
        self.actual_run_index = 0  # Pointer to next optimal turn to execute during Stage 2
        
        # Debouncing & Timing
        self.junction_cooldown = 0.0 # Timestamp barrier to prevent re-triggering while traversing a junction
        self.led_status = False      # Emulated LED indicator (glows when End Zone is reached)
        self.start_time = time.time()
        self.dry_run_time = 0.0
        self.actual_run_time = 0.0

    @staticmethod
    def simplify_path(path):
        """
        Applies canonical LSRB reduction grammar to eliminate all dead-end excursions ('B'):
        
        Grammar Rules:
        - L + B + L -> S  (Turned left into dead end, turned around, turned left out = effectively Straight)
        - L + B + S -> R  (Turned left into dead end, turned around, went straight out = effectively Right)
        - R + B + L -> B  (Turned right, dead end, turned left out = effectively U-turn/Back)
        - S + B + L -> R  (Went straight into dead end, turned around, turned left out = effectively Right)
        - S + B + S -> B  (Went straight into dead end, turned around, straight out = effectively Back)
        - L + B + R -> B  (Turned left into dead end, turned around, turned right out = effectively Back)
        
        Repeats iteratively until all dead-end 'B' characters are reduced to direct path decisions.
        """
        rules = {
            ('L', 'B', 'L'): 'S',
            ('L', 'B', 'S'): 'R',
            ('R', 'B', 'L'): 'B',
            ('S', 'B', 'L'): 'R',
            ('S', 'B', 'S'): 'B',
            ('L', 'B', 'R'): 'B',
        }
        
        current = list(path)
        changed = True
        # Continue reducing triplets until convergence
        while changed:
            changed = False
            for i in range(len(current) - 2):
                triplet = (current[i], current[i+1], current[i+2])
                if triplet in rules:
                    # Replace 3-step detour with single simplified equivalent
                    current = current[:i] + [rules[triplet]] + current[i+3:]
                    changed = True
                    break
        return current

    def handle_junction(self, landmark):
        """
        State machine handling landmark detections:
        :param landmark: Track feature classified by QTREmulator (END_ZONE, DEAD_END, BRANCH_LEFT, etc.)
        :return: Commanded action: 'L', 'R', 'S', 'B', 'STOP', or None
        """
        now = time.time()
        # Enforce debounce cooldown so the robot does not detect the same junction multiple times
        if now < self.junction_cooldown:
            return None

        # --- 1. END ZONE DETECTION ---
        if landmark == "END_ZONE":
            self.led_status = True  # Activate virtual red LED on finish
            if self.stage == "DRY_RUN":
                # Exploration finished: calculate dry run time and prune recorded path
                self.dry_run_time = now - self.start_time
                print(f"[Navigator] END ZONE reached in Dry Run! Time: {self.dry_run_time:.2f}s")
                print(f"[Navigator] Raw recorded path ({len(self.recorded_turns)} turns): {self.recorded_turns}")
                
                # Perform algorithmic path reduction
                self.optimized_path = self.simplify_path(self.recorded_turns)
                print(f"[Navigator] Optimal Shortest Path ({len(self.optimized_path)} turns): {self.optimized_path}")
                
                # Switch stage to Actual Run sprint
                self.stage = "ACTUAL_RUN"
                self.junction_cooldown = now + 2.0
                return "STOP"
            elif self.stage == "ACTUAL_RUN":
                # Sprint finished: record final competition time
                self.actual_run_time = now - self.start_time
                self.stage = "COMPLETED"
                print(f"[Navigator] Completed Actual Run! Time: {self.actual_run_time:.2f}s")
                return "STOP"

        # --- 2. DEAD END DETECTION (U-TURN) ---
        if landmark == "DEAD_END":
            # 1.2s cooldown allows robot to pivot 180° without re-triggering dead end
            self.junction_cooldown = now + 1.2
            if self.stage == "DRY_RUN":
                self.recorded_turns.append("B")
            return "B"

        # --- 3. INTERSECTIONS AND BRANCHES ---
        if landmark in ("BRANCH_LEFT", "BRANCH_RIGHT", "CROSS_OR_T"):
            # 1.0s cooldown allows robot to exit junction geometry cleanly
            self.junction_cooldown = now + 1.0
            
            if self.stage == "DRY_RUN":
                # Trémaux / Left-Hand Rule Priority:
                # 1. Left branch available -> Take Left ('L')
                # 2. Otherwise -> Take Right ('R')
                if landmark in ("BRANCH_LEFT", "CROSS_OR_T"):
                    turn = "L"
                else:
                    turn = "R"
                self.recorded_turns.append(turn)
                print(f"[Navigator] Dry Run Decision at {landmark}: {turn}")
                return turn

            elif self.stage == "ACTUAL_RUN":
                # Stage 2: Replay pre-computed optimal turn from optimized_path list
                if self.actual_run_index < len(self.optimized_path):
                    turn = self.optimized_path[self.actual_run_index]
                    self.actual_run_index += 1
                    print(f"[Navigator] Actual Run Executing Optimal Turn [{self.actual_run_index}/{len(self.optimized_path)}]: {turn}")
                    return turn
                else:
                    # Default straight forward if past sequence bounds
                    return "S"

        return None
