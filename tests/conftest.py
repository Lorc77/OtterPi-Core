import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src" / "gateway"))
sys.path.insert(0, str(ROOT / "src" / "utilities"))
