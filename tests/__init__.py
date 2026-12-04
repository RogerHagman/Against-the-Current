"""Rule checks and headless play-throughs. Run with: python -m unittest"""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")  # the play-throughs make no noise
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
# Saves go to a folder of the run's own, never the player's.
os.environ["AGAINST_THE_CURRENT_SAVES"] = tempfile.mkdtemp(prefix="atc-saves-")
