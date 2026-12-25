"""The one place settings come from: config/project.json."""
import json
from pathlib import Path

ROOT = Path(__file__).parent


def load_config():
    cfg = json.loads((ROOT / "config" / "project.json").read_text(encoding="utf-8"))
    cfg["input_dir"] = ROOT / "data" / "input"
    cfg["output_dir"] = ROOT / "output"
    for name, file in cfg["inputs"].items():
        if not (cfg["input_dir"] / file).exists():
            raise SystemExit(f"missing data/input/{file} ({name}); see data/README.md")
    return cfg
