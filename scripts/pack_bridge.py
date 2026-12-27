"""Create a tar.gz with only the bridge runtime files (no venv, caches, or secrets)."""

from __future__ import annotations

import sys
import tarfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
BRIDGE = PROJECT / "bridge"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else PROJECT / "dist" / "bridge-src.tgz"
OUT.parent.mkdir(parents=True, exist_ok=True)

with tarfile.open(OUT, "w:gz") as archive:
    for name in ("Dockerfile", "requirements.txt"):
        archive.add(BRIDGE / name, arcname=name)
    for path in (BRIDGE / "app").rglob("*"):
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        archive.add(path, arcname=str(path.relative_to(BRIDGE)))
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
