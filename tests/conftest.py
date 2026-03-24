# Ensure project root is on sys.path for test imports
import os
import sys
from pathlib import Path

# Project root is the directory containing this tests folder
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Optionally also add src/ explicitly
SRC = ROOT / 'src'
if SRC.is_dir() and str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
