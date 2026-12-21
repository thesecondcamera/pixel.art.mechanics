"""Local dashboard (Italian) at http://127.0.0.1:8765: only reachable from this computer.

Every page is rendered on the server; every value written by Instagram users is HTML-escaped. Changes are POST
forms carrying a secret made fresh at each start, and requests must name this computer as host.
"""
from __future__ import annotations

import html
import json
import logging
import os
import secrets
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__, colors, export, graph as g, rules, service as sv, settings

log = logging.getLogger("pkc_paddock.dashboard")

IT_COLORS = {"red": "rosso", "blue": "blu", "purple": "viola", "orange": "arancione", "yellow": "giallo",
             "green": "verde", "cyan": "ciano", "pink": "rosa", "white": "bianco", "black": "nero",
             "silver": "argento", "gold": "oro"}
REVIEW_KINDS = {
    "ambiguous": "Più colori nello stesso commento",
    "soft_emoji": "Solo cuori o emoji",
    "earlier_color": "Un commento precedente aveva un altro colore",
    "referral_flagged": "Invito sospetto",
    "referral_bad_code": "Codice invito scritto male",
    "referral_unknown_code": "Codice invito inesistente",
    "registration_hidden": "Commento d'iscrizione nascosto",
}
FLAGS = {"burst": "troppi inviti in pochi minuti", "similar_usernames": "nomi utente molto simili",
         "circular": "si sono invitati a vicenda", "cap": "limite di inviti raggiunto",
         "referrer_suspended": "chi invita è sospeso", "code_used_before_it_existed": "codice usato prima che esistesse"}
OUTCOMES = {"registered": "kart assegnato", "engagement": "commento di un pilota", "ambiguous": "più colori",
            "soft": "solo emoji", "no_color": "nessun colore", "own": "tuo commento", "hidden": "nascosto",
            "closed": "iscrizioni chiuse", "not_registering": "post senza iscrizioni", "suspended": "pilota sospeso",
            "no_author": "autore sconosciuto", None: "in attesa"}
ACTIONS = {"assign": "Assegna questo colore", "dismiss": "Ignora", "set_color": "Usa il colore precedente",
           "approve": "Approva l'invito", "reject": "Rifiuta l'invito", "set_code": "Usa questo codice",
           "suspend": "Sospendi il pilota"}
PAGES = [("home", "Panoramica"), ("piloti", "Piloti"), ("rivedi", "Da rivedere"), ("inviti", "Inviti"),
         ("risposte", "Risposte"), ("commenti", "Commenti"), ("post", "Post"), ("esporta", "Esporta"),
         ("account", "Account")]
EXPORT_FILES = ("roster.json", "participants.csv", "referrals.csv", "referral_ranking.csv", "comments.csv")

CSS = """
:root{--navy:#0B1030;--ink:#040918;--panel:#141a44;--line:#26305e;--cyan:#2FE0F0;--gold:#E0A82E;--cream:#F4F0E0;
--muted:#9aa3c7;--red:#E8333A;--green:#2FCB5A}
*{box-sizing:border-box}body{margin:0;background:var(--ink);color:var(--cream);font:15px/1.45 system-ui,Segoe UI,sans-serif}
header{background:var(--navy);border-bottom:3px solid var(--cyan);padding:14px 22px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.logo{font:700 20px/1 Consolas,monospace;letter-spacing:2px;color:var(--cyan)}.logo b{color:var(--gold)}
.pill{padding:4px 10px;border-radius:12px;background:var(--panel);border:1px solid var(--line);font-size:13px}
.ok{color:var(--green)}.warn{color:var(--gold)}.bad{color:var(--red)}
nav{display:flex;gap:4px;padding:8px 22px;background:var(--navy);flex-wrap:wrap}
nav a{color:var(--muted);text-decoration:none;padding:6px 12px;border-radius:6px}nav a.on,nav a:hover{background:var(--panel);color:var(--cyan)}
main{padding:20px 22px;max-width:1280px}h2{font:700 18px Consolas,monospace;color:var(--cyan);letter-spacing:1px;margin:22px 0 10px}
.cards{display:flex;gap:12px;flex-wrap:wrap}.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 16px;min-width:150px}
.card .n{font:700 28px Consolas,monospace;color:var(--gold)}.card .l{color:var(--muted);font-size:13px}
table{border-collapse:collapse;width:100%;background:var(--panel);border-radius:8px;overflow:hidden}
th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{background:var(--navy);color:var(--muted);font-weight:600;font-size:13px}
td.num{font-family:Consolas,monospace;color:var(--gold)}.sw{display:inline-block;width:14px;height:14px;border-radius:3px;border:1px solid #0008;vertical-align:-2px;margin-right:6px}
form.inline{display:inline}input,select,button{font:inherit;border-radius:6px;border:1px solid var(--line);background:var(--ink);color:var(--cream);padding:5px 8px}
button{background:var(--cyan);color:var(--ink);border:0;font-weight:700;cursor:pointer}button.sec{background:var(--panel);color:var(--cream);border:1px solid var(--line)}
button.danger{background:var(--red);color:#fff}.flash{background:#123d2a;border:1px solid var(--green);padding:10px 14px;border-radius:8px;margin-bottom:14px}
.flash.err{background:#401419;border-color:var(--red)}.note{color:var(--muted);font-size:13px}.box{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:10px 0}
code{background:var(--ink);padding:1px 5px;border-radius:4px;color:var(--cyan)}.txt{white-space:pre-wrap;word-break:break-word;max-width:420px}
.nw{white-space:nowrap}button.small{padding:3px 8px;font-size:13px}
"""


def h(x) -> str:
    return html.escape("" if x is None else str(x), quote=True)


def when(iso):
    t = settings.parse_time(iso) if iso else None
    return t.astimezone().strftime("%d/%m %H:%M") if t else "—"


def key_life(ts) -> str:
    """'chiave valida ancora 52 giorni' / 'chiave senza scadenza' / 'scadenza non indicata'."""
    d = ts.get("days_left")
    if d is None:
        return ('chiave <b class="ok">senza scadenza</b>' if ts.get("expiry_known")
                else 'chiave valida (scadenza non indicata da Meta)')
    return f'chiave valida ancora <b class="{"ok" if d > 10 else "warn"}">{max(0, int(d))} giorni</b>'


def swatch(color, lex):
    return f'<span class="sw" style="background:{h(lex.hex.get(color, "#000"))}"></span>{h(IT_COLORS.get(color, color))}'


class App:
    def __init__(self, svc: sv.Service):
        self.svc = svc
        self.csrf = secrets.token_urlsafe(24)
        self.port = None
        self.lex = colors.load()
        self._media_cache = (0.0, [])
        self.last_diag = None

    # ------------------------------------------------------------------ helpers
    def form(self, act, inner, button, cls="", back="home", confirm=None):
        c = f' onsubmit="return confirm({h(json.dumps(confirm))})"' if confirm else ""
        return (f'<form class="inline" method="post" action="/azione"{c}><input type="hidden" name="csrf" '
                f'value="{self.csrf}"><input type="hidden" name="act" value="{h(act)}"><input type="hidden" '
                f'name="back" value="{h(back)}">{inner}<button class="{cls}">{h(button)}</button></form>')

    def color_select(self, name="color", selected=None):
        opts = "".join(f'<option value="{c}"{" selected" if c == selected else ""}>{IT_COLORS[c]}</option>'
                       for c in colors.COLORS)
        return f'<select name="{name}">{opts}</select>'

    def page(self, current, body, msg=None, err=False, refresh=False):
        ts = self.svc.token_status()
        st = self.svc.status
        acct = (f'<span class="pill">@{h(ts.get("username"))} · {key_life(ts)}</span>'
                if ts.get("logged_in") else '<span class="pill bad">Login non fatto</span>')
        state = {"running": '<span class="ok">● lettura commenti attiva</span>',
                 "waiting_login": '<span class="warn">● in attesa del login</span>',
                 "error": '<span class="bad">● fermo per un errore</span>',
                 "stopped": '<span class="warn">● fermo</span>'}[st["state"]]
        nav = "".join(f'<a href="/?p={k}" class="{"on" if k == current else ""}">{v}</a>' for k, v in PAGES)
        flash = f'<div class="flash{" err" if err else ""}">{h(msg)}</div>' if msg else ""
        if st.get("message"):
            flash += f'<div class="flash err">{h(st["message"])}</div>'
        meta = '<meta http-equiv="refresh" content="60">' if refresh else ""
        return (f'<!doctype html><html lang="it"><head><meta charset="utf-8">{meta}<title>Paddock · Pixel Kart'
                f'</title><style>{CSS}</style></head><body><header><div class="logo">PIXEL KART <b>PADDOCK</b></div>'
                f'{acct}<span class="pill">{state}</span></header><nav>{nav}</nav><main>{flash}{body}'
                f'<p class="note">Paddock {__version__} · dati in <code>{h(settings.data_dir())}</code></p>'
                f'</main></body></html>')

    # ------------------------------------------------------------------ pages
    def p_home(self, db, q):
        s = db.stats()
        st = self.svc.status
        cards = "".join(f'<div class="card"><div class="n">{v}</div><div class="l">{l}</div></div>' for v, l in [
            (s["participants"], "piloti con kart"), (s["comments"], "commenti letti"),
            (s["open_reviews"], "da rivedere"), (s["referrals"], "inviti validi"),
            (s["replies_queued"], "risposte da inviare")])
        lr = st.get("last_round") or {}
        info = (f'Ultimo controllo: <b>{when(st.get("last_round_at"))}</b> · {lr.get("new", 0)} commenti nuovi · '
                f'{lr.get("outcomes", {}).get("registered", 0)} kart assegnati · prossimo tra '
                f'{int((st.get("next_in") or 0) // 60)} min · uso API {st.get("api_usage", 0)}%'
                if st.get("last_round_at") else "Nessun controllo ancora in questa sessione.")
        colours = " ".join(f'<span class="pill">{swatch(c, self.lex)} {n}</span>'
                           for c, n in sorted(s["by_color"].items(), key=lambda x: -x[1]))
        rows = "".join(f'<tr><td class="num">#{r["kart_number"]:03d}</td><td>@{h(r["username"])}</td>'
                       f'<td>{swatch(r["color"], self.lex)}</td><td>{when(r["registered_at"])}</td></tr>'
                       for r in db.q("SELECT p.username, p.registered_at, k.kart_number, k.color FROM karts k JOIN "
                                     "participants p ON p.id = k.participant_id ORDER BY k.kart_number DESC LIMIT 12"))
        posts = db.active_media()
        nopost = ("" if posts else '<div class="flash err">Nessun post da controllare: aggiungi il Reel nella pagina '
                  '<a href="/?p=post">Post</a>.</div>')
        return (f'{nopost}<div class="cards">{cards}</div><div class="box">{info}<br><br>'
                f'{self.form("check_now", "", "Controlla ora")} <span class="note">La pagina si aggiorna da sola '
                f'ogni minuto.</span></div><h2>KART PER COLORE</h2><div>{colours or "Ancora nessun kart."}</div>'
                f'<h2>ULTIMI KART ASSEGNATI</h2><table><tr><th>Kart</th><th>Pilota</th><th>Colore</th><th>Iscritto'
                f'</th></tr>{rows}</table><p class="note">Like e follow non sono verificati in automatico: Instagram '
                f'non dice chi ha messo like. Il kart si assegna solo con il commento.</p>')

    def p_piloti(self, db, q):
        term = (q.get("q") or "").strip().lstrip("@").lower()
        rows = [r for r in db.roster(include_inactive=True) if not term or term in r["username"].lower()]
        out = []
        for r in rows:
            chk = []
            for what in ("like", "follow"):
                if r[f"{what}_status"] == "manually_checked":
                    chk.append(f'<span class="ok" title="{h(r["check_note"] or "")}">✓ {what}</span>')
                else:
                    chk.append(self.form("mark_checked", f'<input type="hidden" name="pid" value="{r["id"]}">'
                                         f'<input type="hidden" name="what" value="{what}">', f"{what} ?", "sec small",
                                         back="piloti"))
            if r["status"] == "registered":
                act = self.form("status", f'<input type="hidden" name="pid" value="{r["id"]}"><input type="hidden" '
                                'name="status" value="suspended">', "Sospendi", "danger small", back="piloti",
                                confirm=f"Sospendere @{r['username']}? Il kart sparisce dalla griglia finché non lo riattivi.")
            else:
                act = '<span class="bad">sospeso</span> ' + self.form(
                    "status", f'<input type="hidden" name="pid" value="{r["id"]}"><input type="hidden" '
                    'name="status" value="registered">', "Riattiva", "sec small", back="piloti")
            name = f'@{h(r["username"])}' + (f'<br><span class="note">sul kart: {h(r["decal_text"])}</span>'
                                               if r["decal_text"] != r["username"] else "")
            out.append(f'<tr><td class="num">#{r["kart_number"]:03d}</td><td>{name}</td><td class="nw">'
                       f'{swatch(r["color"], self.lex)}</td><td class="nw">{when(r["registered_at"])}</td><td class="nw">'
                       f'<code>{h(r["referral_code"])}</code></td><td>'
                       f'{"@" + h(r["referrer_username"]) if r["referrer_username"] else "—"}</td><td class="num">'
                       f'{r["referrals"]}</td><td class="nw">{" ".join(chk)}</td><td>{act}</td></tr>')
        manual = self.form("manual_kart", '<input name="username" placeholder="nome utente" required> '
                           + self.color_select() + ' <input name="note" placeholder="nota (es. chiesto in DM)">',
                           "Dai un kart a mano", back="piloti")
        return (f'<form method="get"><input type="hidden" name="p" value="piloti"><input name="q" value="{h(term)}" '
                f'placeholder="cerca nome utente"> <button class="sec">Cerca</button></form><h2>PILOTI ({len(rows)})</h2>'
                f'<table><tr><th>Kart</th><th>Pilota</th><th>Colore</th><th>Iscritto</th><th>Codice invito</th>'
                f'<th>Invitato da</th><th>Inviti</th><th>Controllo a mano</th><th></th></tr>{"".join(out)}</table>'
                f'<p class="note">Like e follow non si possono verificare in automatico. Se li controlli tu, premi '
                f'«like ?» o «follow ?»: resta scritto «controllato a mano», mai «verificato».</p><h2>KART A MANO</h2><div class="box">{manual}<p class="note">Per chi si iscrive in un altro modo '
                f'(es. in DM). Quando quella persona commenta, il kart viene collegato al suo account.</p></div>')

    def p_rivedi(self, db, q):
        items = db.open_reviews()
        if not items:
            return '<h2>DA RIVEDERE</h2><div class="box">Niente da rivedere. 🏁</div>'
        out = []
        for it in items:
            d = json.loads(it["details"] or "{}")
            base = f'<input type="hidden" name="rid" value="{it["id"]}">'
            forms = []
            for a in rules.REVIEW_ACTIONS.get(it["kind"], ("dismiss",)):
                extra = ""
                if a == "assign":
                    extra = self.color_select(selected=(d.get("candidates") or [None])[0]) + " "
                elif a == "set_code":
                    extra = '<input name="code" placeholder="PKC-XXXXXX" size="12" required> '
                note = "" if a == "dismiss" else '<input name="note" placeholder="nota (facoltativa)" size="16"> '
                forms.append(self.form("review", base + f'<input type="hidden" name="action" value="{a}">' + extra +
                                       note, ACTIONS[a], "sec" if a == "dismiss" else "", back="rivedi"))
            detail = []
            if d.get("text"):
                detail.append(f'<div class="txt">«{h(d["text"])}»</div>')
            if d.get("candidates"):
                detail.append("colori letti: " + ", ".join(IT_COLORS.get(c, c) for c in d["candidates"]))
            if d.get("earlier_color"):
                detail.append(f'prima: {IT_COLORS.get(d["earlier_color"])} · kart: {IT_COLORS.get(d["kart_color"])}')
            if d.get("referrer"):
                detail.append(f'invitato da @{h(d["referrer"])}')
            if d.get("flags"):
                detail.append("motivi: " + ", ".join(FLAGS.get(f, f) for f in d["flags"]))
            if d.get("code"):
                detail.append(f'codice scritto: <code>{h(d["code"])}</code>')
            out.append(f'<div class="box"><b>{h(REVIEW_KINDS.get(it["kind"], it["kind"]))}</b> · '
                       f'@{h(d.get("username", ""))} · <span class="note">{when(it["created_at"])}</span><br>'
                       f'{"<br>".join(detail)}<br><br>{" ".join(forms)}</div>')
        return f'<h2>DA RIVEDERE ({len(items)})</h2>' + "".join(out)

    def p_inviti(self, db, q):
        rank = export.referral_ranking(db)
        rows = "".join(f'<tr><td class="num">{i + 1}</td><td>@{h(r["username"])}</td><td class="num">'
                       f'#{r["kart_number"]:03d}</td><td class="num">{r["referrals"]}</td><td>{r["referrals_flagged"]}'
                       f'</td></tr>' for i, r in enumerate(rank))
        label = {"validated": "valido", "flagged": '<span class="warn">da rivedere</span>', "rejected": "rifiutato"}
        last = "".join(f'<tr><td>{when(r["created_at"])}</td><td>@{h(r["a"])}</td><td>@{h(r["b"])}</td><td>'
                       f'{label[r["status"]]}</td><td>{h(", ".join(FLAGS.get(f, f) for f in json.loads(r["flags"])))}</td></tr>'
                       for r in db.q("SELECT r.*, a.username AS a, b.username AS b FROM referrals r JOIN participants a "
                                     "ON a.id = r.referrer_id JOIN participants b ON b.id = r.referee_id "
                                     "ORDER BY r.created_at DESC LIMIT 100"))
        return (f'<h2>RECRUITMENT KING · CLASSIFICA INVITI</h2><table><tr><th>#</th><th>Pilota</th><th>Kart</th>'
                f'<th>Inviti validi</th><th>Da rivedere</th></tr>{rows}</table><p class="note">Un invito vale solo '
                f'quando l\'amico ottiene il kart commentando un colore con il codice. Taggare non basta.</p>'
                f'<h2>ULTIMI INVITI</h2><table><tr><th>Quando</th><th>Chi invita</th><th>Invitato</th><th>Stato</th>'
                f'<th>Motivi</th></tr>{last}</table>')

    def p_risposte(self, db, q):
        mode = self.svc.cfg["replies"].get("mode", "manual")
        mode_txt = {"off": "spente", "manual": "manuali: le invii tu da qui", "auto": "automatiche"}.get(mode, mode)
        todo = db.q("SELECT r.*, c.username FROM replies r LEFT JOIN comments c ON c.ig_comment_id = r.comment_id "
                    "WHERE r.status IN ('queued', 'failed') ORDER BY r.id")
        rows = "".join(self._reply_row(r) for r in todo)
        sent = "".join(f'<tr><td>{when(r["sent_at"])}</td><td>@{h(r["username"])}</td><td class="txt">'
                       f'{h(r["message"])}</td></tr>' for r in db.q(
                           "SELECT r.*, c.username FROM replies r LEFT JOIN comments c ON c.ig_comment_id = r.comment_id"
                           " WHERE r.status = 'sent' ORDER BY r.sent_at DESC LIMIT 50"))
        allb = self.form("send_replies", "", f"Invia tutte ({len(todo)})", back="risposte") if todo else ""
        return (f'<div class="box">Risposte {h(mode_txt)}. Massimo {self.svc.cfg["replies"].get("max_per_hour")} '
                f'all\'ora, per non sembrare spam. {allb}</div><h2>DA INVIARE</h2><table><tr><th>A</th><th>Messaggio'
                f'</th><th>Stato</th><th></th></tr>{rows}</table><h2>INVIATE</h2><table><tr><th>Quando</th><th>A</th>'
                f'<th>Messaggio</th></tr>{sent}</table>')

    def _reply_row(self, r):
        rid = f'<input type="hidden" name="rid" value="{r["id"]}">'
        state = ("in coda" if r["status"] == "queued" else
                 '<span class="bad">non riuscita</span><br><span class="note">' + h(r["last_error"]) + "</span>")
        return (f'<tr><td>@{h(r["username"])}</td><td class="txt">{h(r["message"])}</td><td>{state}</td><td>'
                + self.form("send_replies", rid, "Invia", back="risposte") + " "
                + self.form("reply_skip", rid, "Salta", "sec", back="risposte") + "</td></tr>")

    def p_commenti(self, db, q):
        flt = q.get("esito") or ""
        sql = "SELECT * FROM comments" + (" WHERE outcome = ?" if flt else "") + " ORDER BY timestamp DESC LIMIT 300"
        rows = "".join(self._comment_row(r) for r in (db.q(sql, flt) if flt else db.q(sql)))
        opts = "".join(f'<option value="{h(k)}"{" selected" if k == flt else ""}>{h(v)}</option>'
                       for k, v in OUTCOMES.items() if k)
        return (f'<form method="get"><input type="hidden" name="p" value="commenti"><select name="esito"><option '
                f'value="">tutti</option>{opts}</select> <button class="sec">Filtra</button></form><h2>COMMENTI '
                f'(ultimi 300)</h2><table><tr><th>Quando</th><th>Autore</th><th>Testo</th><th>Esito</th></tr>{rows}'
                f'</table>')

    def _comment_row(self, r):
        reply = " ↳" if r["parent_ig_comment_id"] else ""
        reason = f'<br><span class="note">{h(r["reason"])}</span>' if r["reason"] else ""
        return (f'<tr><td>{when(r["timestamp"])}</td><td>@{h(r["username"])}{reply}</td><td class="txt">'
                f'{h(r["text"])}</td><td>{h(OUTCOMES.get(r["outcome"], r["outcome"]))}{reason}</td></tr>')

    def p_post(self, db, q):
        rows = []
        for m in db.q("SELECT * FROM media_posts ORDER BY id DESC"):
            n = db.one("SELECT COUNT(*) FROM comments WHERE media_post_id = ?", m["id"])[0]
            snap = db.one("SELECT * FROM engagement_snapshots WHERE media_post_id = ? ORDER BY id DESC LIMIT 1", m["id"])
            tot = (f'{snap["like_count"]} like · {snap["comments_count"]} commenti' if snap else "—")
            reg = self.form("post_toggle", f'<input type="hidden" name="mid" value="{m["id"]}"><input type="hidden" '
                            f'name="field" value="registration_open">', "Chiudi iscrizioni" if m["registration_open"]
                            else "Apri iscrizioni", "sec", back="post")
            act = self.form("post_toggle", f'<input type="hidden" name="mid" value="{m["id"]}"><input type="hidden" '
                            f'name="field" value="active">', "Smetti di leggere" if m["active"] else "Riprendi a leggere",
                            "sec", back="post")
            link = (f'<a href="{h(m["permalink"])}" target="_blank" style="color:var(--cyan)">apri</a>'
                    if m["permalink"] else "")
            role = f'episodio {m["episode"]}' if m["episode"] else "iscrizioni"
            rows.append(f'<tr><td>{h(m["label"] or "")}<br><span class="note">{h(m["ig_media_id"])}</span></td><td>'
                        f'{role}</td><td>{link}</td><td class="num">{n}</td><td>{tot}</td><td>{"sì" if m["registration_open"] else "no"}'
                        f' · {"letto" if m["active"] else "fermo"}</td><td>{reg} {act}</td></tr>')
        recent = ""
        if self.svc.token_status().get("logged_in"):
            try:
                media = self.recent_media()
                recent = "".join(self._media_row(m) for m in media)
                recent = (f'<h2>I TUOI ULTIMI POST</h2><table><tr><th>Data</th><th>Tipo</th><th>Link</th><th>Commenti'
                          f'</th><th></th></tr>{recent}</table>')
            except g.GraphError as e:
                recent = f'<div class="flash err">Non riesco a leggere i tuoi post: {h(e)}</div>'
        add = self.form("post_add", '<input name="ref" placeholder="link del Reel o ID" size="40" required> '
                        '<input name="label" placeholder="nome (es. Trailer)" size="14"> <input name="episode" '
                        'placeholder="episodio (vuoto = iscrizioni)" size="20"> ', "Aggiungi", back="post")
        return (f'<h2>POST CHE LEGGO</h2><table><tr><th>Post</th><th>Ruolo</th><th>Link</th><th>Commenti letti</th>'
                f'<th>Totali</th><th>Iscrizioni · stato</th><th></th></tr>{"".join(rows)}</table><h2>AGGIUNGI</h2>'
                f'<div class="box">{add}<p class="note">Il Reel del trailer è un post di iscrizioni. I post degli '
                f'episodi contano per l\'impegno dei piloti; le iscrizioni lì sono chiuse se non le apri tu.</p></div>'
                f'{recent}')

    def _media_row(self, m):
        add = self.form("post_add", f'<input type="hidden" name="ref" value="{h(m["id"])}"><input name="label" '
                        'placeholder="nome" size="12"> ', "Leggi questo", back="post")
        link = h(m.get("permalink", ""))
        return (f'<tr><td>{when(m.get("timestamp"))}</td><td>{h(m.get("media_type", ""))}</td><td><a href="{link}" '
                f'target="_blank" style="color:var(--cyan)">{link}</a></td><td class="num">'
                f'{h(m.get("comments_count", ""))}</td><td>{add}</td></tr>')

    def recent_media(self):
        import time
        t, cached = self._media_cache
        if time.time() - t < 300 and cached:
            return cached
        media = self.svc.client().media(limit=12)
        self._media_cache = (time.time(), media)
        return media

    def p_esporta(self, db, q):
        folder = os.path.join(settings.data_dir(), "exports")
        files = "".join(f'<li><a style="color:var(--cyan)" href="/scarica/{f}">{f}</a></li>' for f in EXPORT_FILES
                        if os.path.exists(os.path.join(folder, f)))
        return (f'<h2>ESPORTA</h2><div class="box">{self.form("export", "", "Crea i file adesso", back="esporta")}'
                f'<p class="note">Cartella: <code>{h(folder)}</code></p><ul>{files}</ul><p class="note"><b>roster.json'
                f'</b> è la griglia per il prossimo video (numero, nome sul kart, colore). I file CSV si aprono con '
                f'Excel.</p></div>')

    def p_account(self, db, q):
        ts = self.svc.token_status()
        if ts.get("logged_in"):
            renew = (" Si rinnova da sola mentre l'app è aperta." if ts.get("login") == "instagram" and
                     ts.get("days_left") is not None else
                     " Se Meta la invalida (es. togli l'app dal portfolio), ne generi una nuova e la incolli qui.")
            st = (f'<div class="box">Collegato come <b>@{h(ts["username"])}</b> '
                  f'({"Unified login" if ts.get("login") == "unified" else "Instagram login"}): {key_life(ts)}.'
                  f'{h(renew)} ' + self.form("logout", "", "Scollega", "danger", back="account",
                                             confirm="Scollegare l'account?") + "</div>")
        else:
            st = f'<div class="box bad">{h(ts.get("error", "Nessun account collegato."))}</div>'
        diag = ""
        if self.last_diag:
            at, rows = self.last_diag
            diag = (f'<h2>DIAGNOSI DELL\'ULTIMA CHIAVE ({when(at)})</h2><div class="box"><table>' +
                    "".join(f"<tr><th>{h(k)}</th><td>{h(v)}</td></tr>" for k, v in rows) +
                    '</table><p class="note">Qui la chiave non compare mai: puoi fotografare questa tabella e '
                    'mandarla a chi ti aiuta.</p></div>')
        form = self.form("login", '<input type="password" name="token" placeholder="incolla qui la chiave" size="50" '
                         'autocomplete="off" required> ', "Collega", back="account")
        return (f'<h2>ACCOUNT INSTAGRAM</h2>{st}<div class="box">{form}<p class="note">La chiave d\'accesso si crea '
                f'nella tua app Meta (guida, passo 3). Resta solo su questo computer, cifrata con il tuo utente '
                f'Windows, e non compare mai nei log.</p></div>{diag}')

    # ------------------------------------------------------------------ actions
    def act(self, db, f):
        a = f.get("act")
        svc = self.svc
        if a == "check_now":
            svc.check_now()
            return "Controllo avviato: tra qualche secondo vedi i risultati."
        if a == "login":
            try:
                me = sv.login_with_token(f.get("token", ""), svc.store, db, svc.cfg, base=svc.base,
                                         fb_base=svc.fb_base)
            except (sv.LoginError, g.GraphError):
                self.last_diag = (settings.now(), sv.diagnose(f.get("token", ""), svc.cfg, svc.base, svc.fb_base))
                raise
            self.last_diag = None
            svc.status.update(message="")
            svc.start()
            return f"Collegato come @{me.get('username')}. La lettura dei commenti è partita."
        if a == "logout":
            svc.shutdown()
            svc.store.clear()
            svc.status.update(state="waiting_login", message="")
            db.audit("organiser", "logout", "account")
            return "Account scollegato e chiave cancellata da questo computer."
        if a == "post_add":
            ep = (f.get("episode") or "").strip()
            row = sv.add_post(db, svc.client(), f.get("ref", ""), label=f.get("label") or None,
                              episode=int(ep) if ep else None, registration_open=not ep)
            svc.check_now()
            return f"Post aggiunto ({row['ig_media_id']}): lo leggo subito."
        if a == "post_toggle":
            field = f.get("field")
            if field not in ("registration_open", "active"):
                raise rules.ActionError("campo non valido")
            db.run(f"UPDATE media_posts SET {field} = 1 - {field} WHERE id = ?", int(f["mid"]))
            db.audit("organiser", "toggle_" + field, "media", f["mid"])
            return "Fatto."
        if a == "review":
            rules.resolve_review(db, int(f["rid"]), f.get("action"), color=f.get("color"), code=f.get("code"),
                                 note=f.get("note") or None, cfg=svc.cfg)
            return "Fatto."
        if a == "send_replies":
            ids = [int(f["rid"])] if f.get("rid") else None
            from . import poller
            out = poller.Poller(db, svc.client(), svc.cfg).send_replies(ids=ids)
            return (f"Inviate {out['sent']}" + (f", non riuscite {out['failed']}" if out["failed"] else "") +
                    (f", {out['left']} restano per il limite orario" if out["left"] else "") + ".")
        if a == "reply_skip":
            db.run("UPDATE replies SET status = 'skipped', last_error = 'skipped by the organiser' WHERE id = ?",
                   int(f["rid"]))
            return "Risposta saltata."
        if a == "status":
            rules.set_status(db, int(f["pid"]), f.get("status"), note=f.get("note") or None)
            return "Fatto."
        if a == "mark_checked":
            rules.mark_checked(db, int(f["pid"]), f.get("what"), f.get("note") or None)
            return "Segnato come controllato a mano."
        if a == "manual_kart":
            p = rules.add_manual(db, f.get("username", ""), f.get("color"), note=f.get("note") or None, cfg=svc.cfg)
            return f"Kart #{db.kart_of(p['id'])['kart_number']:03d} dato a @{p['username']}."
        if a == "export":
            export.export_all(db)
            return "File creati."
        raise rules.ActionError("azione sconosciuta")


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        server_version = "paddock"

        def log_message(self, fmt, *args):
            log.debug("http " + fmt, *args)

        def _host_ok(self):
            return self.headers.get("Host") in (f"127.0.0.1:{app.port}", f"localhost:{app.port}")

        def _send(self, status, body, ctype="text/html; charset=utf-8", headers=None):
            raw = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; "
                             "script-src 'unsafe-inline'; img-src 'self' data:")
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, "forbidden", "text/plain")
            u = urllib.parse.urlparse(self.path)
            q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
            if u.path.startswith("/scarica/"):
                name = u.path.rsplit("/", 1)[-1]
                p = os.path.join(settings.data_dir(), "exports", name)
                if name not in EXPORT_FILES or not os.path.exists(p):
                    return self._send(404, "not found", "text/plain")
                ctype = "application/json" if name.endswith(".json") else "text/csv; charset=utf-8"
                return self._send(200, open(p, "rb").read(), ctype,
                                  {"Content-Disposition": f'attachment; filename="{name}"'})
            if u.path != "/":
                return self._send(404, "not found", "text/plain")
            pg = q.get("p", "home")
            fn = getattr(app, "p_" + pg, None) if pg in dict(PAGES) else None
            if fn is None:
                pg, fn = "home", app.p_home
            db = app.svc.db()
            try:
                body = fn(db, q)
                html_out = app.page(pg, body, q.get("msg"), q.get("err") == "1", refresh=(pg == "home"))
            except Exception as e:                                                    # noqa: BLE001
                log.exception("page %s", pg)
                html_out = app.page(pg, "", f"Errore: {e}", True)
            finally:
                db.con.close()
            self._send(200, html_out)

        def do_POST(self):
            if not self._host_ok():
                return self._send(403, "forbidden", "text/plain")
            n = min(int(self.headers.get("Content-Length", 0) or 0), 100_000)
            f = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace"),
                                                             keep_blank_values=True).items()}
            origin = self.headers.get("Origin")
            if (not secrets.compare_digest(f.get("csrf", ""), app.csrf) or
                    (origin and origin not in (f"http://127.0.0.1:{app.port}", f"http://localhost:{app.port}"))):
                return self._send(403, "Richiesta rifiutata: ricarica la pagina.", "text/plain; charset=utf-8")
            back = f.get("back") if f.get("back") in dict(PAGES) else "home"
            db = app.svc.db()
            err = False
            try:
                msg = app.act(db, f)
            except (rules.ActionError, sv.LoginError, LookupError, ValueError) as e:
                msg, err = str(e), True
            except g.GraphError as e:
                msg, err = f"Instagram: {e}", True
            except Exception as e:                                                    # noqa: BLE001
                log.exception("action %s", f.get("act"))
                msg, err = f"Errore inatteso: {e}", True
            finally:
                db.con.close()
            loc = "/?" + urllib.parse.urlencode({"p": back, "msg": msg, **({"err": "1"} if err else {})})
            self._send(303, "", headers={"Location": loc})
    return Handler


def build_server(svc: sv.Service, port=8765):
    app = App(svc)
    for p in range(port, port + 10):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), make_handler(app))
            break
        except OSError:
            continue
    else:
        raise OSError(f"no free port between {port} and {port + 9}")
    app.port = srv.server_address[1]
    return srv, app


def serve(svc: sv.Service, port=8765, open_browser=True):
    srv, app = build_server(svc, port)
    url = f"http://127.0.0.1:{app.port}/"
    log.info("dashboard: %s  (close this window to stop)", url)
    svc.start()
    if open_browser:
        threading.Timer(0.8, webbrowser.open, args=(url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        svc.shutdown()
