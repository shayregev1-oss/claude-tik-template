"""Fills routine/morning.md from the personal config (kept OUTSIDE the repo).
Usage: python3 -I scripts/render_routine.py [config_path] > rendered.md
Default config: $TIK_LIVE_DIR/config.json (TIK_LIVE_DIR defaults to /mnt/project-files/app-data).
Fails if any {{KEY}} is left unfilled."""
import json, os, pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent
live = os.environ.get("TIK_LIVE_DIR", "/mnt/project-files/app-data")
cfg_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(live, "config.json")
cfg = json.load(open(cfg_path, encoding="utf-8"))
cfg.setdefault("LIVE_DIR", live)
text = (root / "routine" / "morning.md").read_text(encoding="utf-8")
text = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: str(cfg.get(m.group(1), m.group(0))), text)
left = sorted(set(re.findall(r"\{\{([A-Z_]+)\}\}", text)))
if left:
    sys.stderr.write("missing config keys: " + ", ".join(left) + "\n"); sys.exit(1)
sys.stdout.write(text)
