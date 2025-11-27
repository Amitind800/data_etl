# tests/conftest.py
import sys
from pathlib import Path

# Add project root directory to sys.path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
