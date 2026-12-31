"""Windowless launcher for Luke's HUD (used by Desktop & Startup shortcuts)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hud.server import serve  # noqa: E402

if __name__ == "__main__":
    no_open = "--no-browser" in sys.argv
    port_num = 8787
    for arg in sys.argv[1:]:
        if arg.startswith("--port="):
            port_num = int(arg.split("=", 1)[1])
    serve(port=port_num, open_browser=not no_open)
