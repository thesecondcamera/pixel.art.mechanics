"""Settings (config/paddock.toml) and where the app keeps its data."""
from __future__ import annotations

import os
import sys
import tomllib
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "config", "paddock.toml")

DEFAULTS = {
    "registration": {"closes_at": "", "soft_emoji": "review", "first_kart_number": 1},
    "referral": {"late_code_hours": 24, "burst_max": 5, "burst_minutes": 15, "max_per_driver": 0,
                 "similar_prefix": 6},
    "replies": {"mode": "manual", "max_per_hour": 60,
                "registered": "@{username} kart #{kart:03d} is yours: {color}! Your code: {code}",
                "ambiguous": "@{username} reply with just ONE color to claim your kart!"},
    "polling": {"interval_seconds": 120, "full_sweep_minutes": 60, "metrics_minutes": 60, "api_version": "v27.0"},
}


def data_dir() -> str:
    """The app's private folder: database, encrypted token, logs, exports, backups.

    Windows: Documents\\PixelKart Paddock, so it survives downloading a new version of the code.
    Elsewhere: paddock_data/ next to the code (git-ignored). PKC_PADDOCK_DATA overrides both.
    """
    d = os.environ.get("PKC_PADDOCK_DATA")
    if not d:
        if sys.platform == "win32":
            d = os.path.join(_windows_documents(), "PixelKart Paddock")
        else:
            d = os.path.join(ROOT, "paddock_data")
    os.makedirs(d, exist_ok=True)
    return d


def _windows_documents() -> str:
    """The real Documents folder (it can be moved, e.g. into OneDrive)."""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:   # CSIDL_PERSONAL
            return buf.value
    except Exception:                                                                            # noqa: BLE001
        pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def load(path: str = CONFIG_PATH) -> dict:
    cfg = {k: dict(v) for k, v in DEFAULTS.items()}
    if os.path.exists(path):
        with open(path, "rb") as f:
            for section, values in tomllib.load(f).items():
                cfg.setdefault(section, {}).update(values)
    return cfg


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_time(s: str | None) -> datetime | None:
    """ISO times, including Instagram's '2017-05-19T23:27:28+0000'."""
    if not s:
        return None
    s = s.strip()
    if len(s) >= 5 and s[-5] in "+-" and s[-3] != ":":
        s = s[:-2] + ":" + s[-2:]
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat() if dt else None
