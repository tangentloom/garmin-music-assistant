"""Compile the Garmin watch app with the installed Connect IQ SDK.

Uses Java 17 explicitly because the laptop's PATH also contains Oracle Java 8.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
GARMIN = PROJECT / "garmin"


def active_sdk() -> Path:
    cfg = Path(os.environ["APPDATA"]) / "Garmin" / "ConnectIQ" / "current-sdk.cfg"
    if not cfg.exists():
        raise SystemExit(f"Active SDK config not found: {cfg}")
    path = Path(cfg.read_text(encoding="utf-8").strip())
    if not path.exists():
        raise SystemExit(f"Active SDK path does not exist: {path}")
    return path


def java17() -> Path:
    candidates: list[Path] = []
    home = os.getenv("JAVA_HOME", "").strip()
    if home:
        candidates.append(Path(home) / "bin" / "java.exe")
    base = Path(r"C:\Program Files\Eclipse Adoptium")
    if base.exists():
        candidates.extend(sorted(base.glob("jdk-17*/bin/java.exe"), reverse=True))
    for candidate in candidates:
        if candidate.exists():
            version = subprocess.run([str(candidate), "-version"], capture_output=True, text=True)
            text = version.stderr + version.stdout
            match = re.search(r'version "(\d+)', text)
            if match and int(match.group(1)) >= 11:
                return candidate
    raise SystemExit("No Java 11+ runtime found (expected Temurin 17)")


def ensure_config() -> None:
    config = GARMIN / "source" / "Config.mc"
    if config.exists():
        return
    example = PROJECT / "examples" / "Config.example.mc"
    shutil.copyfile(example, config)
    print(
        "created garmin/source/Config.mc from examples/Config.example.mc "
        "(empty defaults; configure via Garmin App Settings or edit it locally)"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", default="fenix7x")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--typecheck", type=int, default=1, choices=[0, 1, 2, 3])
    parser.add_argument("--warn", action="store_true")
    parser.add_argument("--tag", default="", help="optional output tag, e.g. sim")
    parser.add_argument("--export", action="store_true", help="build a store .iq package for every manifest product")
    args = parser.parse_args()

    ensure_config()
    sdk = active_sdk()
    java = java17()
    out_dir = GARMIN / "bin"
    out_dir.mkdir(exist_ok=True)
    key = GARMIN / "keys" / "developer_key.der"
    if not key.exists():
        raise SystemExit(f"Signing key missing: {key}")

    if args.export:
        parts = ["music-assistant"]
        if args.tag:
            parts.append(args.tag)
        out = out_dir / ("-".join(parts) + ".iq")
        cmd = [
            str(java),
            "-Xms1g",
            "-Dfile.encoding=UTF-8",
            "-cp",
            str(sdk / "bin" / "monkeybrains.jar"),
            "com.garmin.monkeybrains.Monkeybrains",
            "-f", "monkey.jungle",
            "-e",
            "-o", str(out),
            "-y", str(key),
            "-l", str(args.typecheck),
        ]
        print(f"SDK {sdk.name}; export package; java {java}")
    else:
        parts = ["music-assistant", args.device]
        if args.tag:
            parts.append(args.tag)
        if args.release:
            parts.append("release")
        out = out_dir / ("-".join(parts) + ".prg")
        cmd = [
            str(java),
            "-Xms1g",
            "-Dfile.encoding=UTF-8",
            "-cp",
            str(sdk / "bin" / "monkeybrains.jar"),
            "com.garmin.monkeybrains.Monkeybrains",
            "-f", "monkey.jungle",
            "-d", args.device,
            "-o", str(out),
            "-y", str(key),
            "-l", str(args.typecheck),
        ]
        print(f"SDK {sdk.name}; device {args.device}; java {java}")
    if args.release:
        cmd.append("-r")
    if args.warn:
        cmd.append("-w")

    result = subprocess.run(cmd, cwd=GARMIN)
    if result.returncode != 0:
        sys.exit(result.returncode)
    if not out.exists():
        raise SystemExit("Compiler returned success but no output was produced")
    print(f"built {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
