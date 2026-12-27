"""Generate the base 40x40 launcher icon and per-device icon overrides.

Garmin requires the launcher icon to match each product's declared size (30px
to 70px across supported watches). The base resources folder holds the 40x40
icon; devices with another icon size get a `resources-<device>` folder that
overrides the LauncherIcon drawable.

Pure standard library (no Pillow) so the generated PNGs are reproducible.
Run from anywhere: `python scripts/make_icon.py`.
"""

from __future__ import annotations

import json
import os
import re
import struct
import zlib
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
GARMIN = PROJECT / "garmin"
MANIFEST = GARMIN / "manifest.xml"
BASE_SIZE = 40

BG = (11, 18, 32, 255)
ACCENT = (79, 195, 247, 255)
WHITE = (255, 255, 255, 255)
TRANSPARENT = (0, 0, 0, 0)

DRAWABLE_XML = """<resources>
    <drawables>
        <bitmap id="LauncherIcon" filename="launcher_icon.png" />
    </drawables>
</resources>
"""


def sample(size: int, x: float, y: float) -> tuple[int, int, int, int]:
    """Colour of the icon at pixel (x, y) for an icon of edge length `size`."""
    scale = size / 40.0
    cx = cy = (size - 1) / 2.0
    d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
    if d > 19.5 * scale:
        return TRANSPARENT
    if d > 16.5 * scale:
        return ACCENT
    x0, x1 = 15.0 * scale, 27.0 * scale
    if x0 <= x <= x1:
        half = (x1 - x) * 0.58
        if abs(y - cy) <= half:
            return WHITE
    return BG


def render(size: int) -> bytes:
    """Render with 4x supersampling and return raw RGBA rows."""
    ss = 4
    rows = []
    for py in range(size):
        row = bytearray([0])
        for px in range(size):
            r = g = b = a = 0
            for sy in range(ss):
                for sx in range(ss):
                    c = sample(size, px + (sx + 0.5) / ss - 0.5, py + (sy + 0.5) / ss - 0.5)
                    # Premultiply alpha for averaging.
                    r += c[0] * c[3]
                    g += c[1] * c[3]
                    b += c[2] * c[3]
                    a += c[3]
            n = ss * ss
            if a == 0:
                row.extend(TRANSPARENT)
            else:
                row.extend((round(r / a), round(g / a), round(b / a), round(a / n)))
        rows.append(bytes(row))
    return b"".join(rows)


def chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def png_bytes(size: int) -> bytes:
    raw = render(size)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    return png


def manifest_products() -> list[str]:
    text = MANIFEST.read_text(encoding="utf-8")
    return re.findall(r'<iq:product\s+id="([^"]+)"', text)


def sdk_devices() -> Path:
    """Locate the installed Connect IQ device profiles."""
    cfg = Path(os.environ.get("APPDATA", "")) / "Garmin" / "ConnectIQ" / "current-sdk.cfg"
    candidates = []
    if cfg.exists():
        sdk = Path(cfg.read_text(encoding="utf-8").strip())
        candidates.append(sdk.parent / "Devices")
        candidates.append(sdk / "Devices")
    candidates.append(Path(os.environ.get("APPDATA", "")) / "Garmin" / "ConnectIQ" / "Devices")
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    raise SystemExit("Connect IQ device profiles not found; install the Connect IQ SDK first")


def icon_size(devices: Path, device: str) -> tuple[int, int]:
    data = json.loads((devices / device / "compiler.json").read_text(encoding="utf-8"))
    icon = data["launcherIcon"]
    return int(icon["width"]), int(icon["height"])


def write_icon(folder: Path, width: int, height: int) -> None:
    if width != height:
        raise SystemExit(f"Unsupported non-square launcher icon {width}x{height}")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "drawable.xml").write_text(DRAWABLE_XML, encoding="utf-8")
    (folder / "launcher_icon.png").write_bytes(png_bytes(width))


def main() -> None:
    devices = sdk_devices()
    base = GARMIN / "resources" / "drawables" / "launcher_icon.png"
    base.write_bytes(png_bytes(BASE_SIZE))
    print(f"base {base.relative_to(PROJECT)} ({BASE_SIZE}x{BASE_SIZE})")

    # Remove stale generated override folders for products no longer in the manifest.
    products = manifest_products()
    wanted = {f"resources-{device}" for device in products}
    for child in GARMIN.iterdir():
        if child.is_dir() and child.name.startswith("resources-") and child.name not in wanted:
            for item in sorted(child.rglob("*"), reverse=True):
                if item.is_file():
                    item.unlink()
                elif item.is_dir():
                    item.rmdir()
            child.rmdir()

    cache: dict[int, bytes] = {BASE_SIZE: base.read_bytes()}
    overrides = 0
    for device in products:
        width, height = icon_size(devices, device)
        if (width, height) == (BASE_SIZE, BASE_SIZE):
            continue
        folder = GARMIN / f"resources-{device}" / "drawables"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "drawable.xml").write_text(DRAWABLE_XML, encoding="utf-8")
        if width not in cache:
            cache[width] = png_bytes(width)
        (folder / "launcher_icon.png").write_bytes(cache[width])
        overrides += 1
    print(f"products={len(products)} overrides={overrides} sizes={sorted(cache)}")


if __name__ == "__main__":
    main()
