"""Dashboard and command line end to end, against the fake Instagram API of test_paddock_graph."""
import http.client
import json
import re
import threading
import time
import urllib.parse

import pytest

from pkc_paddock import cli, dashboard, service as sv, tokens
from test_paddock_graph import TOKEN, Fake, make_handler
from http.server import ThreadingHTTPServer


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("PKC_PADDOCK_DATA", str(tmp_path))
    fake = Fake()
    api = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(fake))
    threading.Thread(target=api.serve_forever, daemon=True).start()
    fake.base = f"http://127.0.0.1:{api.server_address[1]}"
    svc = sv.Service(store=tokens.TokenStore(str(tmp_path), use_dpapi=False), base=fake.base,
                     db_path=str(tmp_path / "paddock.sqlite3"))
    srv, app = dashboard.build_server(svc, port=18765)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield fake, svc, app
    srv.shutdown()
    svc.shutdown()
    api.shutdown()


class Browser:
    def __init__(self, app, host=None):
        self.app = app
        self.host = host or f"127.0.0.1:{app.port}"

    def req(self, method, path, form=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=10)
        body = urllib.parse.urlencode(form) if form is not None else None
        hd = {"Host": self.host, **(headers or {})}
        if body is not None:
            hd["Content-Type"] = "application/x-www-form-urlencoded"
        c.request(method, path, body=body, headers=hd)
        r = c.getresponse()
        return r.status, r.getheader("Location"), r.read().decode("utf-8", "replace")

    def get(self, page="home", **q):
        st, _, body = self.req("GET", "/?" + urllib.parse.urlencode({"p": page, **q}))
        assert st == 200
        return body

    def act(self, act, back="home", **fields):
        st, loc, _ = self.req("POST", "/azione", {"csrf": self.app.csrf, "act": act, "back": back, **fields})
        assert st == 303, st
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(loc).query))
        return q.get("msg", ""), q.get("err") == "1"


def wait_for(cond, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.1)
    return False


def test_dashboard_end_to_end(env):
    fake, svc, app = env
    b = Browser(app)
    assert "Login non fatto" in b.get()
    # foreign hosts and forms without the secret are refused
    assert Browser(app, host="evil.example:80").req("GET", "/")[0] == 403
    assert b.req("POST", "/azione", {"act": "logout"})[0] == 403
    assert b.req("POST", "/azione", {"csrf": app.csrf, "act": "logout"},
                 headers={"Origin": "http://evil.example"})[0] == 403

    msg, err = b.act("login", "account", token="too short")
    assert err and "chiave" in msg
    msg, err = b.act("login", "account", token="WRONG" + TOKEN)
    assert err and "rifiutato" in msg
    page = b.get("account")
    assert "DIAGNOSI" in page and "WRONG" + TOKEN not in page and "inizia con «WRO…»" in page
    msg, err = b.act("login", "account", token=TOKEN)
    assert not err and "pixel.art.mechanics" in msg
    assert TOKEN not in b.get("account")

    fake.add("c1", 0, "1", "marco", "rosso <script>alert(1)</script>")
    fake.add("c2", 1, "2", "giulia", "blu o verde?")
    fake.add("c3", 2, "3", "zoe", "🟡")
    assert "Leggi questo" in b.get("post")
    msg, err = b.act("post_add", "post", ref="https://www.instagram.com/reel/EXAMPLE1/?igsh=xyz", label="Trailer")
    assert not err, msg
    db = svc.db()
    assert wait_for(lambda: db.stats()["participants"] == 2), svc.status

    page = b.get("commenti")
    assert "<script>alert(1)" not in page and "&lt;script&gt;alert(1)" in page
    for p, _ in dashboard.PAGES:
        body = b.get(p)
        assert "Errore" not in body, p
    assert "#001" in b.get("piloti") and "giulia" in b.get("rivedi")

    rid = db.open_reviews()[0]["id"]
    msg, err = b.act("review", "rivedi", rid=rid, action="assign", color="green")
    assert not err, msg
    assert [r["username"] for r in db.roster()] == ["marco", "zoe", "giulia"]
    msg, err = b.act("send_replies", "risposte")
    assert not err and "Inviate" in msg
    # 3 kart replies; the "which colour?" reply was dropped because giulia got her kart before it went out
    assert len(fake.posted) == 3
    assert db.one("SELECT status FROM replies WHERE kind = 'ambiguous'")[0] == "skipped"
    pid = db.participant_by_user("1")["id"]
    msg, err = b.act("mark_checked", "piloti", pid=pid, what="follow", note="visto a mano")
    assert db.participant(pid)["follow_status"] == "manually_checked"
    msg, err = b.act("manual_kart", "piloti", username="@Friend.Dm", color="silver")
    assert not err and "#004" in msg
    msg, err = b.act("manual_kart", "piloti", username="friend.dm", color="red")
    assert err

    msg, err = b.act("export", "esporta")
    st, _, body = b.req("GET", "/scarica/roster.json")
    assert st == 200 and [k["kart"] for k in json.loads(body)["karts"]] == [1, 2, 3, 4]
    assert b.req("GET", "/scarica/..%2Ftoken.json")[0] == 404

    msg, err = b.act("logout", "account")
    assert not err and svc.store.load() is None


def test_cli(env, capsys):
    fake, svc, app = env
    assert cli.main(["prova", "voglio il ROSSO pkc-7xq2mk"]) == 0
    out = capsys.readouterr().out
    assert "colore: rosso" in out
    assert cli.main(["stato"]) == 0
    assert "login non fatto" in capsys.readouterr().out
    assert cli.main(["kart", "@someone", "gold"]) == 0
    assert "#001" in capsys.readouterr().out
    assert cli.main(["kart", "someone", "gold"]) == 1
    assert cli.main(["pilota", "someone", "like", "--nota", "visto"]) == 0
    assert "like manually_checked" in capsys.readouterr().out
    assert cli.main(["esporta"]) == 0
    assert cli.main(["backup"]) == 0
    assert re.search(r"paddock-\d{4}-\d\d-\d\d\.sqlite3", capsys.readouterr().out)
