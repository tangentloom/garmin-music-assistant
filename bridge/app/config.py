"""Environment-driven bridge configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    ma_url: str
    ma_token: str
    bridge_token: str
    service_version: str = "0.1.0"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            ma_url=os.getenv("MA_URL", "http://127.0.0.1:8095").rstrip("/"),
            ma_token=os.getenv("MA_TOKEN", "").strip(),
            bridge_token=os.getenv("BRIDGE_TOKEN", "").strip(),
            service_version=os.getenv("SERVICE_VERSION", "0.1.0"),
        )

    def validate(self) -> None:
        if not self.bridge_token:
            raise RuntimeError("BRIDGE_TOKEN must be set (long random secret)")
        if not self.ma_url.startswith(("http://", "https://")):
            raise RuntimeError("MA_URL must start with http:// or https://")
