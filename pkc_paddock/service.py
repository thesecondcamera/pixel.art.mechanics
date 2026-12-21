"""The running app: background polling, login, posts to watch, daily backups and logs.

Shared by the dashboard and the command line. Each thread opens its own database connection.
"""
from __future__ import annotations

import glob
import logging
import logging.handlers
import os
import re
import sqlite3
import threading
from datetime import datetime

from . import db as dbm, graph as g, poller as pl, settings, tokens

log = logging.getLogger("pkc_paddock")


# ---------------------------------------------------------------------------------------------- logging
class _Redact(logging.Filter):
    def filter(self, record):
        record.msg = g.redact(str(record.msg))
        if record.args:
            record.args = tuple(g.redact(str(a)) if isinstance(a, str) else a for a in record.args)
        return True


def setup_logging(console=True, level=logging.INFO):
    root = logging.getLogger("pkc_paddock")
    if getattr(root, "_pkc_ready", False):
        return
    root.setLevel(level)
    folder = os.path.join(settings.data_dir(), "logs")
    os.makedirs(folder, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S")
    fh = logging.handlers.RotatingFileHandler(os.path.join(folder, "paddock.log"), maxBytes=1_000_000, backupCount=5,
                                              encoding="utf-8")
    fh.setFormatter(fmt)
    fh.addFilter(_Redact())
    root.addHandler(fh)
    if console:
        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%H:%M:%S"))
        ch.addFilter(_Redact())
        root.addHandler(ch)
    root._pkc_ready = True


# ---------------------------------------------------------------------------------------------- account
class LoginError(Exception):
    pass


def _identify_instagram(token, version, base):
    me = g.Graph(token, version=version, base=base).me()
    if me.get("account_type") not in (None, "BUSINESS", "MEDIA_CREATOR"):
        raise LoginError(f"l'account @{me.get('username')} non è professionale ({me.get('account_type')})")
    return me, {}


def _scope_targets(info) -> list[str]:
    """Instagram account ids named in the token's granular scopes (debug_token)."""
    ids = []
    for gs in (info or {}).get("granular_scopes") or []:
        if str(gs.get("scope", "")).startswith("instagram"):
            for t in gs.get("target_ids") or []:
                if str(t) not in ids:
                    ids.append(str(t))
    return ids


def _unified_accounts(c: g.Graph, info) -> tuple[list[dict], str]:
    """Accounts a Unified-login token can act for, and how they were found.

    Meta's documented way is /me/assigned_instagram_accounts; some configurations return an empty list there
    while the token's permissions still name the account, so those ids are tried next.
    """
    try:
        accounts = c.assigned_accounts()
    except g.TokenError:
        raise
    except g.GraphError as e:
        log.info("assigned_instagram_accounts: %s", e)
        accounts = []
    if accounts:
        return accounts, "assigned_instagram_accounts"
    found = []
    for i in _scope_targets(info):
        try:
            r = c.get(i, fields="id,username")
        except g.GraphError as e:
            log.info("account %s from the token's permissions: %s", i, e)
            continue
        if r.get("username"):
            found.append({"id": str(r.get("id") or i), "username": r["username"]})
    return found, "granular_scopes"


def _identify_unified(token, version, base):
    c = g.Graph(token, version=version, base=base)
    info = {}
    try:
        info = c.debug_token(token)
    except g.TokenError:
        raise
    except g.GraphError as e:
        log.info("token details unavailable (%s)", e)
    accounts, how = _unified_accounts(c, info)
    if not accounts:
        raise LoginError("Meta accetta la chiave, ma non le ha collegato nessun account Instagram. Guarda la diagnosi "
                         "qui sotto: di solito manca l'invito da tester accettato su instagram.com, oppure l'account "
                         "non era selezionato quando hai premuto «Generate token»")
    acct = accounts[0]
    if len(accounts) > 1:
        log.warning("token sees %d Instagram accounts; using @%s", len(accounts), acct.get("username"))
    log.info("Instagram account found via %s", how)
    me = {"id": str(acct["id"]), "user_id": str(acct["id"]), "username": acct.get("username")}
    return me, info


def diagnose(token: str, cfg=None, base=g.BASE, fb_base=g.FB_BASE) -> list[tuple[str, str]]:
    """What Meta says about a token, in plain words, without ever showing the token. For the Account page."""
    cfg = cfg or settings.load()
    version = cfg["polling"]["api_version"]
    token = (token or "").strip()
    out = [("Lunghezza e inizio", f"{len(token)} caratteri, inizia con «{token[:3]}…»" if token else "vuota")]
    kind = "Unified login" if token.startswith("EAA") else "Instagram login" if token.startswith("IG") else "?"
    out.append(("Tipo di chiave (dall'inizio)", kind))
    if not token:
        return out
    fb = g.Graph(token, version=version, base=fb_base, retries=1)
    info = {}
    try:
        info = fb.debug_token(token)
        out.append(("Valida per Meta", "sì" if info.get("is_valid") else "no"))
        out.append(("Tipo per Meta", str(info.get("type", "?"))))
        out.append(("App", str(info.get("application", "?"))))
        exp = int(info.get("expires_at") or 0)
        out.append(("Scadenza", "nessuna" if exp == 0 else settings.iso(datetime.fromtimestamp(exp).astimezone())))
        out.append(("Permessi", ", ".join(info.get("scopes") or []) or "nessuno"))
        targets = _scope_targets(info)
        out.append(("Account Instagram nei permessi", f"{len(targets)}" + (f" (id {', '.join(targets)})" if targets else "")))
    except g.GraphError as e:
        out.append(("Dettagli della chiave (debug_token)", f"non disponibili: {e}"))
    try:
        me = fb.get("me", fields="id,name")
        out.append(("Chi è la chiave (/me)", f"{me.get('name', '?')} (id {me.get('id', '?')})"))
    except g.GraphError as e:
        out.append(("Chi è la chiave (/me)", f"errore: {e}"))
    try:
        acc = fb.assigned_accounts()
        out.append(("Account assegnati", ", ".join("@" + a.get("username", "?") for a in acc) or "nessuno"))
    except g.GraphError as e:
        out.append(("Account assegnati", f"errore: {e}"))
    for i in _scope_targets(info):
        try:
            r = fb.get(i, fields="id,username")
            out.append((f"Account {i}", "@" + str(r.get("username", "?"))))
        except g.GraphError as e:
            out.append((f"Account {i}", f"errore: {e}"))
    if kind != "Unified login":
        try:
            me = g.Graph(token, version=version, base=base, retries=1).me()
            out.append(("graph.instagram.com /me", f"@{me.get('username')} ({me.get('account_type')})"))
        except g.GraphError as e:
            out.append(("graph.instagram.com /me", f"errore: {e}"))
    return [(k, g.redact(v).replace(token, "***")) for k, v in out]


def login_with_token(token: str, store: tokens.TokenStore, db, cfg=None, base=g.BASE, fb_base=g.FB_BASE,
                     expires_in=None) -> dict:
    """Check a token with Instagram, then keep it (encrypted) and remember which account it is.

    Accepts both kinds of token Meta hands out: "API setup with Instagram login" (IGAA..., graph.instagram.com)
    and "API setup with Unified login" (EAA..., system user, graph.facebook.com).
    """
    cfg = cfg or settings.load()
    version = cfg["polling"]["api_version"]
    token = (token or "").strip()
    if len(token) < 20 or any(c.isspace() for c in token):
        raise LoginError("questa non sembra una chiave d'accesso Instagram (deve essere una riga lunga, senza spazi)")
    if token.startswith("IG"):
        order = ["instagram"]
    elif token.startswith("EAA"):
        order = ["unified"]
    else:
        order = ["instagram", "unified"]
    last = None
    for kind in order:
        try:
            if kind == "instagram":
                me, info = _identify_instagram(token, version, base)
            else:
                me, info = _identify_unified(token, version, fb_base)
            break
        except g.TokenError as e:
            last = e
        except g.PermissionDenied as e:
            raise LoginError(f"alla chiave manca un permesso: {e}") from None
        except g.GraphError as e:
            raise LoginError(f"Instagram non ha risposto come previsto: {e}") from None
    else:
        raise LoginError("Meta ha rifiutato la chiave: è scaduta, incompleta o di un'altra app") from last

    never, known = False, None
    if kind == "unified":
        exp_at = int(info.get("expires_at") or 0) if info else None
        if exp_at:
            expires_in = max(1, exp_at - int(datetime.now().timestamp()))
        else:                                   # 0 = never expires; no details = Meta did not say
            never, known = True, bool(info)
        scopes = set(info.get("scopes") or [])
        missing = {"instagram_basic", "instagram_manage_comments"} - scopes if scopes else set()
        if missing:
            raise LoginError("alla chiave mancano i permessi " + ", ".join(sorted(missing)) +
                             ": aggiungili nella configurazione e genera una nuova chiave")
        if scopes and "instagram_manage_insights" not in scopes:
            log.warning("token without instagram_manage_insights: Reel views will not be recorded")
    store.save(tokens.new_record(token, expires_in, me, login=kind, never_expires=never, expiry_known=known))
    db.set_meta("ig_user_id", str(me.get("user_id") or me.get("id") or ""))
    db.set_meta("ig_id", str(me.get("id") or ""))
    db.set_meta("ig_username", me.get("username") or "")
    db.audit("organiser", "login", "account", me.get("username"), after={"login": kind})
    log.info("logged in as @%s (%s login)", me.get("username"), kind)
    return me


_SHORTCODE = re.compile(r"instagram\.com/(?:[\w.]+/)?(?:reel|reels|p|tv)/([\w-]+)", re.I)


def find_media(client: g.Graph, ref: str):
    """A media id, or the link of one of the account's own posts -> (media id, media info or None)."""
    ref = ref.strip()
    if ref.isdigit():
        return ref, None
    m = _SHORTCODE.search(ref)
    if not m:
        raise LookupError("scrivi l'ID del post oppure il suo link (https://www.instagram.com/reel/...)")
    for media in client.media(limit=50):
        pm = _SHORTCODE.search(media.get("permalink") or "")
        if pm and pm.group(1) == m.group(1):
            return media["id"], media
    raise LookupError("non trovo questo post tra gli ultimi 50 del tuo account")


def add_post(db, client: g.Graph, ref, label=None, episode=None, registration_open=True):
    media_id, info = find_media(client, ref)
    info = info or client.get(media_id, fields="id,media_type,permalink,timestamp")
    row = db.add_media(media_id, label=label, role="episode" if episode else "registration", episode=episode,
                       permalink=info.get("permalink"), media_type=info.get("media_type"),
                       posted_at=info.get("timestamp"), registration_open=registration_open)
    db.audit("organiser", "watch_post", "media", media_id, after={"label": label, "episode": episode,
                                                                  "registration_open": registration_open})
    return row


def make_client(store: tokens.TokenStore, cfg=None, base=g.BASE, fb_base=g.FB_BASE) -> g.Graph:
    """A client for the stored token, on the right host for its kind."""
    cfg = cfg or settings.load()
    rec = store.load()
    if not rec or not rec.get("access_token"):
        raise LookupError("login non fatto: collega l'account Instagram")
    if rec.get("login") == "unified":
        return g.Graph(store.token, version=cfg["polling"]["api_version"], base=fb_base,
                       ig_user_id=rec.get("user_id") or rec.get("id"))
    return g.Graph(store.token, version=cfg["polling"]["api_version"], base=base)


# ---------------------------------------------------------------------------------------------- backups
def backup(db_path=None, keep=14) -> str | None:
    """A copy of the database, at most one per day, the last `keep` days kept."""
    src = db_path or os.path.join(settings.data_dir(), "paddock.sqlite3")
    if not os.path.exists(src):
        return None
    folder = os.path.join(os.path.dirname(src), "backups")
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, f"paddock-{datetime.now().strftime('%Y-%m-%d')}.sqlite3")
    if not os.path.exists(out):
        with sqlite3.connect(src) as a, sqlite3.connect(out) as b:
            a.backup(b)
        log.info("backup saved: %s", out)
    for old in sorted(glob.glob(os.path.join(folder, "paddock-*.sqlite3")))[:-keep]:
        os.remove(old)
    return out


# ---------------------------------------------------------------------------------------------- service
class Service:
    """Polling in a background thread, with a status the dashboard can show."""

    def __init__(self, cfg=None, store=None, base=g.BASE, db_path=None, fb_base=g.FB_BASE):
        self.cfg = cfg or settings.load()
        self.store = store or tokens.TokenStore()
        self.base, self.fb_base = base, fb_base
        self.db_path = db_path
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.thread: threading.Thread | None = None
        self.status = {"state": "stopped", "message": "", "last_round": None, "last_round_at": None,
                       "next_in": None, "rounds": 0, "api_usage": 0}

    def db(self):
        return dbm.DB(self.db_path)

    def client(self) -> g.Graph:
        return make_client(self.store, self.cfg, self.base, self.fb_base)

    def token_status(self):
        try:
            return tokens.status(self.store.load())
        except Exception as e:                                                         # noqa: BLE001
            return {"logged_in": False, "error": f"chiave salvata illeggibile: {e}"}

    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self):
        if self.running():
            return
        if not self.token_status().get("logged_in"):
            self.status.update(state="waiting_login", message="Fai il login con la chiave d'accesso Instagram.")
            return
        self.stop.clear()
        self.wake.clear()
        self.thread = threading.Thread(target=self._run, name="paddock-poller", daemon=True)
        self.thread.start()

    def shutdown(self):
        self.stop.set()
        self.wake.set()
        if self.thread:
            self.thread.join(timeout=10)

    def check_now(self):
        if self.running():
            self.wake.set()
        else:
            self.start()

    def _refresh_token(self):
        try:
            tokens.refresh_if_due(self.store, lambda t: g.refresh_long_lived(t, base=self.base))  # Instagram login only
        except g.GraphError as e:
            log.warning("token refresh failed (will retry later): %s", e)

    def _run(self):
        db = self.db()
        backup(db.path)
        self.status.update(state="running", message="")
        p = pl.Poller(db, self.client(), self.cfg)

        def on_round(summary, wait):
            self.status.update(state="running", message="", last_round=summary, rounds=self.status["rounds"] + 1,
                               last_round_at=settings.now(), next_in=wait, api_usage=p.client.usage)
            got = summary["outcomes"].get("registered", 0)
            log.info("round: %d new comments, %d new karts", summary["new"], got)
            backup(db.path)                                    # at most one copy per day

        def on_error(e, wait):
            self.status.update(message=f"{e} (nuovo tentativo tra {int(wait // 60)} min)", next_in=wait)

        try:
            p.watch(self.stop, on_round=on_round, on_error=on_error, token_refresh=self._refresh_token, wake=self.wake)
            self.status.update(state="stopped")
        except g.TokenError:
            self.status.update(state="error", message="Instagram non accetta più la chiave d'accesso: rifai il login.")
            log.error("token rejected: polling stopped")
        except g.PermissionDenied as e:
            self.status.update(state="error", message=f"Permesso mancante nell'app Meta: {e}")
            log.error("permission denied: %s", e)
        except Exception as e:                                                           # noqa: BLE001
            self.status.update(state="error", message=f"Errore inatteso: {e}")
            log.exception("polling stopped by an unexpected error")
