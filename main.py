import os
import runpy
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
CORE_DIR = ROOT_DIR / "WAFA_Game_Complete" / "Core"

for path_item in (str(CORE_DIR), str(ROOT_DIR)):
    if path_item not in sys.path:
        sys.path.insert(0, path_item)

os.environ["PYTHONPATH"] = f"{CORE_DIR}:{ROOT_DIR}:{os.environ.get('PYTHONPATH', '')}"
runpy.run_path(str(CORE_DIR / "wafa_launcher.py"), run_name="__main__")
