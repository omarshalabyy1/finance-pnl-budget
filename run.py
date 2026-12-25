"""Rebuild everything: clean tables, checks file, Power BI project. Usage: python run.py [--no-backgrounds]"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
extra = [a for a in sys.argv[1:] if a == "--no-backgrounds"]
for script, args in [("analysis/prepare.py", []), ("analysis/write_checks.py", []), ("powerbi/build_pbip.py", extra)]:
    print(f"== {script}")
    subprocess.run([sys.executable, str(ROOT / script), *args], check=True)
