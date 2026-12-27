"""Generate garmin/source/Config.mc for sideloaded/developer builds.

Store builds should leave Config.mc empty and use Garmin App Settings instead.
This script writes compile-time defaults without ever printing the token.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
OUT = PROJECT / "garmin" / "source" / "Config.mc"


def token_from_env_file(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("BRIDGE_TOKEN="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit(f"BRIDGE_TOKEN not found in {path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.getenv("GARMIN_BRIDGE_URL", ""))
    parser.add_argument("--token", default=os.getenv("GARMIN_BRIDGE_TOKEN", ""))
    parser.add_argument("--env-file", type=Path, help="read BRIDGE_TOKEN from a local bridge .env file")
    parser.add_argument("--stdout", action="store_true", help="print Config.mc with the token redacted")
    args = parser.parse_args()

    url = args.url.strip().rstrip("/")
    token = args.token.strip()
    if not token and args.env_file:
        token = token_from_env_file(args.env_file)
    if not url or not url.startswith(("http://", "https://")):
        raise SystemExit("Pass --url (or GARMIN_BRIDGE_URL) starting with https:// (http:// only for local stubs)")
    if not token or token == "replace-with-bridge-token":
        raise SystemExit("Pass --token, set GARMIN_BRIDGE_TOKEN, or pass --env-file")
    if '"' in url or '"' in token or "\n" in token:
        raise SystemExit("Unsupported quote/newline in url or token")

    content = (
        "// Generated file - gitignored. Do not commit secrets.\n"
        "module Config {\n"
        f'    const BRIDGE_URL = "{url}";\n'
        f'    const BRIDGE_TOKEN = "{token}";\n'
        "}\n"
    )
    if args.stdout:
        print(content.replace(token, "<redacted>"))
        return
    OUT.write_text(content, encoding="utf-8")
    print(f"wrote {OUT} (url={url}, token=<redacted {len(token)} chars>)")


if __name__ == "__main__":
    main()
