"""Instagram client, poller and token store against a fake Graph API on localhost."""
import json
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import pytest

from pkc_paddock import db as dbm, graph as g, poller as pl, rules, settings, tokens

TOKEN = "IGAAtestTOKENvalue123"
UTOKEN = "EAAunifiedSYSTEMuserTOKEN456"           # "API setup with Unified login" token


class Fake:
    """State of the fake API: comments of media M1, newest first, pages of 2."""

    def __init__(self):
        self.comments = []
        self.posted = []
        self.calls = []
        self.fail = None            # (status, error dict, headers) for the next call
        self.expand_ok = True
        self.page = 2
        self.accounts = [{"id": "17841", "username": "pixel.art.mechanics"}]
        self.scopes = ["instagram_basic", "instagram_manage_comments", "instagram_manage_insights"]
        self.expires_at = 0
        self.targets = ["17841"]

    def add(self, cid, minute, uid, name, text, replies=()):
        self.comments.insert(0, {"id": cid, "text": text, "timestamp": f"2026-12-20T10:{minute:02d}:00+0000",
                                 "from": {"id": uid, "username": name}, "username": name, "hidden": False,
                                 "like_count": 0,
                                 "replies": {"data": [dict(r, parent_id=cid) for r in replies]}})


def make_handler(fake):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, status, body, headers=None):
            raw = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _route(self, method, params):
            u = urlparse(self.path)
            fake.calls.append((method, u.path, {k: v[0] for k, v in params.items() if k != "access_token"}))
            if params.get("access_token", [""])[0] not in (TOKEN, UTOKEN):
                return self._send(400, {"error": {"message": "Invalid OAuth access token", "type": "OAuthException",
                                                  "code": 190}})
            if fake.fail:
                status, err, headers = fake.fail
                fake.fail = None
                return self._send(status, {"error": err}, headers)
            usage = {"X-Business-Use-Case-Usage": json.dumps({"17841": [{"type": "instagram", "call_count": 12,
                                                                         "total_cputime": 3, "total_time": 5}]})}
            p = u.path.split("/")[2:]
            if p == ["me", "assigned_instagram_accounts"]:
                return self._send(200, {"data": fake.accounts}, usage)
            if p == ["debug_token"]:
                return self._send(200, {"data": {"type": "SYSTEM_USER", "is_valid": True, "scopes": fake.scopes,
                                                 "application": "Pixel Kart Paddock", "expires_at": fake.expires_at,
                                                 "granular_scopes": [{"scope": s_, "target_ids": fake.targets}
                                                                     for s_ in fake.scopes if s_ != "instagram_basic"]
                                                 + [{"scope": "instagram_basic"}]}})
            if p == ["17841"] and "username" in params.get("fields", [""])[0]:
                return self._send(200, {"id": "17841", "username": "pixel.art.mechanics"})
            if p == ["17841", "media"]:
                p = ["me", "media"]
            if p == ["me"]:
                return self._send(200, {"id": "app-1", "user_id": "17841", "username": "pixel.art.mechanics",
                                        "account_type": "BUSINESS"}, usage)
            if len(p) == 2 and p[1] == "comments":
                fields = params.get("fields", [""])[0]
                if "replies{" in fields and not fake.expand_ok:
                    return self._send(400, {"error": {"message": "Tried accessing nonexisting field (replies)",
                                                      "code": 100}})
                off = int(params.get("after", ["0"])[0])
                items = [json.loads(json.dumps(c)) for c in fake.comments[off:off + fake.page]]
                if "replies{" not in fields:
                    for c in items:
                        c.pop("replies")
                body = {"data": items}
                if off + fake.page < len(fake.comments):
                    body["paging"] = {"next": f"http://{self.headers['Host']}{u.path}?fields={fields}"
                                              f"&access_token={TOKEN}&after={off + fake.page}"}
                return self._send(200, body, usage)
            if len(p) == 2 and p[1] == "replies" and method == "GET":
                c = next(c for c in fake.comments if c["id"] == p[0])
                return self._send(200, {"data": [dict(r) for r in c["replies"]["data"]]})
            if len(p) == 2 and p[1] == "replies" and method == "POST":
                fake.posted.append((p[0], params["message"][0]))
                return self._send(200, {"id": f"r{len(fake.posted)}"})
            if p == ["me", "media"]:
                return self._send(200, {"data": [{"id": "17900001", "media_type": "VIDEO", "timestamp":
                                                  "2026-12-20T09:00:00+0000", "comments_count": len(fake.comments),
                                                  "permalink": "https://www.instagram.com/reel/EXAMPLE1/"}]})
            if len(p) == 1 and p[0] != "me":
                return self._send(200, {"like_count": 321, "comments_count": len(fake.comments), "media_type": "VIDEO",
                                        "permalink": "https://www.instagram.com/reel/EXAMPLE/"})
            if len(p) == 2 and p[1] == "insights":
                m = params["metric"][0]
                if m == "shares":
                    return self._send(400, {"error": {"message": "metric not supported", "code": 100}})
                return self._send(200, {"data": [{"name": m, "values": [{"value": 1000 if m == "views" else 7}]}]})
            return self._send(404, {"error": {"message": "unknown path", "code": 100}})

        def do_GET(self):
            self._route("GET", parse_qs(urlparse(self.path).query))

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            self._route("POST", parse_qs(self.rfile.read(n).decode()))
    return H


@pytest.fixture
def api():
    fake = Fake()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(fake))
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    fake.base = f"http://127.0.0.1:{srv.server_address[1]}"
    yield fake
    srv.shutdown()


@pytest.fixture
def d():
    x = dbm.DB(":memory:")
    x.set_meta("ig_user_id", "17841")
    x.set_meta("ig_username", "pixel.art.mechanics")
    x.add_media("M1", "Trailer")
    return x


def client(api, token=TOKEN):
    return g.Graph(token, base=api.base, sleep=lambda s: None, timeout=5)


def test_me_and_usage(api):
    c = client(api)
    assert c.me()["username"] == "pixel.art.mechanics"
    assert c.usage == 12


def test_comments_follow_pages_and_flatten_replies(api):
    api.add("c1", 0, "1", "marco", "red", replies=[{"id": "c1r", "text": "blue!", "timestamp": "2026-12-20T10:03:00+0000",
                                                   "from": {"id": "2", "username": "anna"}}])
    for i in range(2, 6):
        api.add(f"c{i}", i, str(i + 10), f"user{i}", "gold")
    got = list(client(api).comments("M1"))
    assert [c["id"] for c in got] == ["c5", "c4", "c3", "c2", "c1", "c1r"]
    assert got[-1]["parent_id"] == "c1"


def test_replies_fallback_when_expansion_refused(api):
    api.expand_ok = False
    api.add("c1", 0, "1", "marco", "red", replies=[{"id": "c1r", "text": "x", "timestamp": "2026-12-20T10:03:00+0000",
                                                   "from": {"id": "2", "username": "anna"}}])
    c = client(api)
    assert [x["id"] for x in c.comments("M1")] == ["c1", "c1r"]
    assert c.expand_replies is False


def test_errors_are_classified_and_token_is_never_shown(api):
    with pytest.raises(g.TokenError) as e:
        client(api, token="WRONGtoken").me()
    assert "WRONGtoken" not in str(e.value)
    api.fail = (400, {"message": "Application request limit reached", "code": 4},
                {"X-Business-Use-Case-Usage": json.dumps({"1": [{"call_count": 100,
                                                                 "estimated_time_to_regain_access": 7}]})})
    with pytest.raises(g.RateLimited) as e:
        client(api).me()
    assert e.value.retry_after == 7 * 60
    api.fail = (403, {"message": "missing permission", "code": 10}, {})
    with pytest.raises(g.PermissionDenied):
        client(api).me()
    api.fail = (500, {"message": "temporary", "code": 2, "is_transient": True}, {})
    assert client(api).me()["user_id"] == "17841"                      # retried
    assert g.redact(f"https://x/?a=1&access_token={TOKEN}&b=2") == "https://x/?a=1&access_token=***&b=2"


def test_network_error_after_retries():
    c = g.Graph(TOKEN, base="http://127.0.0.1:9", sleep=lambda s: None, timeout=1, retries=1)
    with pytest.raises(g.NetworkError):
        c.me()


def test_poller_registers_replies_and_metrics(api, d):
    cfg = settings.load()
    cfg["replies"]["mode"] = "auto"
    api.add("c1", 0, "1", "marco", "rosso")
    api.add("c2", 1, "17841", "pixel.art.mechanics", "welcome drivers")
    api.add("c3", 2, "3", "anna", "red or blue")
    p = pl.Poller(d, client(api), cfg)
    s = p.run_once()
    assert s["new"] == 3 and s["outcomes"] == {"registered": 1, "own": 1, "ambiguous": 1}
    assert s["replies"]["sent"] == 2
    assert {t for t, _ in api.posted} == {"c1", "c3"}
    assert "kart #001" in dict(api.posted)["c1"]
    snap = d.one("SELECT * FROM engagement_snapshots")
    assert snap["like_count"] == 321
    m = json.loads(snap["metrics"])
    assert m["insights"]["views"] == 1000 and m["errors"]                    # unsupported metric recorded

    # second round: nothing new, nothing sent twice; incremental stops early
    api.calls.clear()
    s = p.run_once()
    assert s["new"] == 0 and s["outcomes"] == {} and s["replies"]["sent"] == 0
    api.add("c4", 5, "4", "luca", "verde")
    s = p.run_once()
    assert s["new"] == 1 and s["outcomes"] == {"registered": 1}
    assert [r["kart_number"] for r in d.roster()] == [1, 2]


def test_reply_rate_cap_and_manual_mode(api, d):
    cfg = settings.load()
    cfg["replies"]["max_per_hour"] = 2
    for i in range(4):
        api.add(f"c{i}", i, str(i + 1), f"user{i}", "gold")
    p = pl.Poller(d, client(api), cfg)
    s = p.run_once()
    assert s["outcomes"] == {"registered": 4} and s["replies"] is None      # manual: nothing sent by itself
    assert api.posted == []
    out = p.send_replies()
    assert out == {"sent": 2, "failed": 0, "skipped": 0, "left": 2}
    assert p.send_replies()["sent"] == 0


def test_watch_stops_on_bad_token(api, d):
    p = pl.Poller(d, client(api, token="expired"), settings.load())
    with pytest.raises(g.TokenError):
        p.watch(threading.Event())


def test_token_store_and_refresh(tmp_path):
    st = tokens.TokenStore(str(tmp_path), use_dpapi=False)
    assert tokens.status(st.load()) == {"logged_in": False}
    rec = tokens.new_record(" " + TOKEN + "\n", None, {"user_id": "17841", "username": "pixel.art.mechanics"})
    st.save(rec)
    assert st.token() == TOKEN
    import os, stat
    assert stat.S_IMODE(os.stat(st.path).st_mode) == 0o600
    now = datetime.now(timezone.utc)
    assert tokens.status(st.load(), now)["should_refresh"] is False                     # too young
    later = now + timedelta(days=20)
    assert tokens.status(st.load(), later)["should_refresh"] is True
    called = []
    assert tokens.refresh_if_due(st, lambda t: called.append(t) or {"access_token": "NEW", "expires_in": 5184000},
                                 later)
    assert called == [TOKEN] and st.token() == "NEW" and st.load()["username"] == "pixel.art.mechanics"
    assert st.load()["expiry_known"] is True
    st.clear()
    with pytest.raises(LookupError):
        st.token()


def test_token_store_falls_back_when_encryption_fails(tmp_path, monkeypatch):
    def broken(data, protect):
        raise OSError("DPAPI failed (5)")
    monkeypatch.setattr(tokens, "_dpapi", broken)
    st = tokens.TokenStore(str(tmp_path), use_dpapi=True)
    st.save(tokens.new_record(TOKEN))
    assert st.path.endswith("token.json") and st.token() == TOKEN

    # encryption working again: the next save encrypts and removes the plain copy
    monkeypatch.setattr(tokens, "_dpapi", lambda data, protect: bytes(reversed(data)))
    st.save(tokens.new_record("SECOND" + TOKEN))
    assert st.path.endswith("token.dpapi") and not (tmp_path / "token.json").exists()
    assert st.token() == "SECOND" + TOKEN and TOKEN.encode() not in (tmp_path / "token.dpapi").read_bytes()
    st.clear()
    assert st.load() is None


def test_unified_login_token(api, d, tmp_path):
    from pkc_paddock import service as sv
    st = tokens.TokenStore(str(tmp_path), use_dpapi=False)
    me = sv.login_with_token(UTOKEN, st, d, base="http://127.0.0.1:9", fb_base=api.base)   # IG host never used
    assert me["username"] == "pixel.art.mechanics" and d.meta("ig_user_id") == "17841"
    rec = st.load()
    assert rec["login"] == "unified" and rec["expires_at"] is None and rec["expiry_known"] is True
    stt = tokens.status(rec)
    assert stt["days_left"] is None and stt["should_refresh"] is False
    c = sv.make_client(st, base="http://127.0.0.1:9", fb_base=api.base)
    assert c.ig_user_id == "17841" and c.base == api.base
    assert c.media()[0]["id"] == "17900001"
    assert ("GET", "/v27.0/17841/media") in [(m, path) for m, path, _ in api.calls]
    api.add("c1", 0, "1", "marco", "rosso")
    p = pl.Poller(d, c, settings.load())
    assert p.run_once()["outcomes"] == {"registered": 1}


def test_unified_login_problems(api, d, tmp_path):
    from pkc_paddock import service as sv
    st = tokens.TokenStore(str(tmp_path), use_dpapi=False)
    api.scopes = ["instagram_basic"]
    with pytest.raises(sv.LoginError, match="instagram_manage_comments"):
        sv.login_with_token(UTOKEN, st, d, fb_base=api.base)
    api.scopes = ["instagram_basic", "instagram_manage_comments"]
    api.accounts, api.targets = [], []
    with pytest.raises(sv.LoginError, match="tester"):
        sv.login_with_token(UTOKEN, st, d, fb_base=api.base)
    diag = dict(sv.diagnose(UTOKEN, fb_base=api.base))
    assert diag["Account assegnati"] == "nessuno" and diag["Account Instagram nei permessi"] == "0"
    assert UTOKEN not in repr(diag) and diag["Tipo di chiave (dall'inizio)"] == "Unified login"
    # assigned list empty but the permissions name the account: still found
    api.targets = ["17841"]
    assert sv.login_with_token(UTOKEN, st, d, fb_base=api.base)["username"] == "pixel.art.mechanics"
    st.clear()
    api.targets = []
    with pytest.raises(sv.LoginError, match="rifiutato"):
        sv.login_with_token("EAAwrongTOKENxxxxxxxxxxxx", st, d, fb_base=api.base)
    assert st.load() is None
    api.accounts = [{"id": "17841", "username": "pixel.art.mechanics"}]
    api.expires_at = 2_000_000_000
    sv.login_with_token(UTOKEN, st, d, fb_base=api.base)
    assert st.load()["expires_at"].startswith("2033") and tokens.status(st.load())["should_refresh"] is False
