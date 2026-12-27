"""Compile the watch app for every product listed in garmin/manifest.xml.

Usage:
    python scripts/build_matrix.py [--jobs 2] [--typecheck 1] [--release]

Prints one line per device and a final pass/fail summary. Failed devices are
retried once sequentially to absorb occasional transient compiler crashes.
Exits non-zero if any device still fails.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import re
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
MANIFEST = PROJECT / "garmin" / "manifest.xml"
BUILD = PROJECT / "scripts" / "build_garmin.py"


def products() -> list[str]:
    return re.findall(r'<iq:product\s+id="([^"]+)"', MANIFEST.read_text(encoding="utf-8"))


def build_one(device: str, args: argparse.Namespace) -> tuple[str, bool, str, float]:
    started = time.time()
    cmd = [sys.executable, str(BUILD), "--device", device, "--typecheck", str(args.typecheck)]
    if args.release:
        cmd.append("--release")
    result = subprocess.run(cmd, cwd=PROJECT, capture_output=True, text=True)
    output = (result.stdout + "\n" + result.stderr).strip()
    ok = result.returncode == 0 and "BUILD SUCCESSFUL" in output
    detail = ""
    if ok:
        match = re.search(r"built .*?\((\d+) bytes\)", output)
        detail = f"{match.group(1)}B" if match else "ok"
    else:
        lines = [line for line in output.splitlines() if "ERROR" in line or "error" in line]
        detail = lines[0] if lines else output.splitlines()[-1] if output else "failed"
    return device, ok, detail, time.time() - started


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--typecheck", type=int, default=1, choices=[0, 1, 2, 3])
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()

    devices = products()
    print(f"Building {len(devices)} devices with jobs={args.jobs} typecheck={args.typecheck} release={args.release}", flush=True)
    failures: list[tuple[str, str]] = []
    started = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = {pool.submit(build_one, device, args): device for device in devices}
        done = 0
        for future in concurrent.futures.as_completed(futures):
            device, ok, detail, elapsed = future.result()
            done += 1
            print(f"[{done:3d}/{len(devices)}] {'PASS' if ok else 'FAIL'} {device:26} {detail} ({elapsed:.1f}s)", flush=True)
            if not ok:
                failures.append((device, detail))

    if failures:
        print(f"Retrying {len(failures)} failed device(s) sequentially...", flush=True)
        still_failed: list[tuple[str, str]] = []
        for device, _ in failures:
            device, ok, detail, elapsed = build_one(device, args)
            print(f"[retry] {'PASS' if ok else 'FAIL'} {device:26} {detail} ({elapsed:.1f}s)", flush=True)
            if not ok:
                still_failed.append((device, detail))
        failures = still_failed

    total = time.time() - started
    print(f"Summary: {len(devices) - len(failures)}/{len(devices)} passed in {total:.0f}s", flush=True)
    for device, detail in failures:
        print(f"  FAIL {device}: {detail}")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
