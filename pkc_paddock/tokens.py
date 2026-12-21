"""Where the Instagram access token lives on the organiser's computer.

Windows: encrypted with DPAPI for the current Windows user (CryptProtectData). The file is useless on another
computer or to another Windows account. Elsewhere (tests, Linux, macOS): a file readable only by the owner.

The token never goes into config files, logs, exports or the database.
"""
from __future__ import annotations

import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone

from . import settings

log = logging.getLogger("pkc_paddock.tokens")

LIFETIME = timedelta(days=60)
REFRESH_WHEN_LEFT = timedelta(days=45)      # refresh about every two weeks
MIN_AGE = timedelta(hours=24)               # Instagram refuses to refresh younger tokens


# ---------------------------------------------------------------------------------------------- DPAPI
def _dpapi(data: bytes, protect: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    pb = ctypes.POINTER(BLOB)
    crypt32.CryptProtectData.argtypes = [pb, wintypes.LPCWSTR, pb, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, pb]
    crypt32.CryptUnprotectData.argtypes = [pb, ctypes.c_void_p, pb, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD,
                                           pb]
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    buf = ctypes.create_string_buffer(data, len(data))
    src = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    dst = BLOB()
    entropy_raw = b"pkc-paddock"
    ebuf = ctypes.create_string_buffer(entropy_raw, len(entropy_raw))
    entropy = BLOB(len(entropy_raw), ctypes.cast(ebuf, ctypes.POINTER(ctypes.c_char)))
    flags = 0x1                                                               # CRYPTPROTECT_UI_FORBIDDEN
    if protect:
        ok = crypt32.CryptProtectData(ctypes.byref(src), "pkc-paddock", ctypes.byref(entropy), None, None, flags,
                                      ctypes.byref(dst))
    else:
        ok = crypt32.CryptUnprotectData(ctypes.byref(src), None, ctypes.byref(entropy), None, None, flags,
                                        ctypes.byref(dst))
    if not ok:
        raise OSError(f"DPAPI failed ({ctypes.GetLastError()})")
    try:
        return ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        kernel32.LocalFree(ctypes.cast(dst.pbData, ctypes.c_void_p))


class TokenStore:
    def __init__(self, folder: str | None = None, use_dpapi: bool | None = None):
        self.folder = folder or settings.data_dir()
        self.dpapi = (sys.platform == "win32") if use_dpapi is None else use_dpapi
        self.dpapi_path = os.path.join(self.folder, "token.dpapi")
        self.plain_path = os.path.join(self.folder, "token.json")
        self.path = self.dpapi_path if self.dpapi else self.plain_path

    def load(self) -> dict | None:
        if self.dpapi and os.path.exists(self.dpapi_path):
            return json.loads(_dpapi(open(self.dpapi_path, "rb").read(), protect=False).decode("utf-8"))
        if os.path.exists(self.plain_path):
            return json.loads(open(self.plain_path, "rb").read().decode("utf-8"))
        return None

    def save(self, rec: dict):
        raw = json.dumps(rec).encode("utf-8")
        path = self.plain_path
        if self.dpapi:
            try:
                raw, path = _dpapi(raw, protect=True), self.dpapi_path
            except Exception as e:                                                       # noqa: BLE001
                # never lose the login because of the encryption layer; say so in the log
                log.warning("Windows encryption unavailable (%s): token kept in a private file instead", e)
        tmp = path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        os.replace(tmp, path)
        other = self.plain_path if path == self.dpapi_path else self.dpapi_path
        if os.path.exists(other):
            os.remove(other)
        self.path = path

    def clear(self):
        for p in (self.dpapi_path, self.plain_path):
            if os.path.exists(p):
                os.remove(p)

    def token(self) -> str:
        rec = self.load()
        if not rec or not rec.get("access_token"):
            raise LookupError("not logged in: run 'paddock login' first")
        return rec["access_token"]


def new_record(access_token: str, expires_in: int | None = None, user: dict | None = None, login="instagram",
               never_expires=False, expiry_known=None) -> dict:
    """login: 'instagram' (graph.instagram.com, 60 days, refreshable) or 'unified' (graph.facebook.com system
    user token: expires or not depending on the Meta configuration, not refreshable by the app)."""
    now = datetime.now(timezone.utc)
    if never_expires:
        exp = None
    else:
        exp = settings.iso(now + (timedelta(seconds=int(expires_in)) if expires_in else LIFETIME))
    rec = {"access_token": access_token.strip(), "obtained_at": settings.iso(now), "expires_at": exp,
           "expiry_known": (bool(expires_in) or never_expires) if expiry_known is None else expiry_known,
           "login": login}
    if user:
        rec.update({"user_id": str(user.get("user_id") or ""), "id": str(user.get("id") or ""),
                    "username": user.get("username"), "account_type": user.get("account_type")})
    return rec


def status(rec: dict | None, now: datetime | None = None) -> dict:
    """Days left (None = no expiry) and whether it is time to refresh."""
    if not rec:
        return {"logged_in": False}
    now = now or datetime.now(timezone.utc)
    base = {"logged_in": True, "username": rec.get("username"), "login": rec.get("login", "instagram"),
            "expiry_known": rec.get("expiry_known", False)}
    if not rec.get("expires_at"):
        return {**base, "days_left": None, "expired": False, "should_refresh": False}
    exp = settings.parse_time(rec["expires_at"])
    got = settings.parse_time(rec["obtained_at"])
    left = exp - now
    refreshable = base["login"] == "instagram"
    return {**base, "days_left": round(left.total_seconds() / 86400, 1), "expired": left.total_seconds() <= 0,
            "should_refresh": refreshable and (now - got) >= MIN_AGE and left <= REFRESH_WHEN_LEFT}


def refresh_if_due(store: TokenStore, refresh_fn, now: datetime | None = None) -> bool:
    """Refresh the stored token when it is due. refresh_fn(token) -> {'access_token', 'expires_in'}."""
    rec = store.load()
    st = status(rec, now)
    if not st.get("logged_in") or st["expired"] or not st["should_refresh"]:
        return False
    out = refresh_fn(rec["access_token"])
    new = new_record(out["access_token"], out.get("expires_in"), login=rec.get("login", "instagram"))
    for k in ("user_id", "id", "username", "account_type"):
        if k in rec:
            new[k] = rec[k]
    store.save(new)
    log.info("access token refreshed: valid for %s more days", status(new)["days_left"])
    return True
