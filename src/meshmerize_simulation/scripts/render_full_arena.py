"""Compatibility entry point using the canonical manifest and exporter."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).with_name("create_arena_blender.py")), run_name="__main__")
