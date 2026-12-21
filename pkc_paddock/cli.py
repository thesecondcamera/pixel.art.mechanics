"""Command line (Italian), e.g. `python -m pkc_paddock avvia`. Run without arguments for the list.

Everything here is also in the dashboard; the command line is for checks, scripts and recovery.
"""
from __future__ import annotations

import argparse
import getpass
import json
import sys

from . import __version__, colors, export, graph as g, poller as pl, rules, service as sv, settings, tokens
from .dashboard import FLAGS, IT_COLORS, OUTCOMES, REVIEW_KINDS


def _db():
    from . import db as dbm
    return dbm.DB()


def _participant(d, username):
    p = d.one("SELECT * FROM participants WHERE lower(username) = lower(?)", username.lstrip("@"))
    if p is None:
        raise rules.ActionError(f"@{username.lstrip('@')} non ha un kart")
    return p


def cmd_avvia(a):
    from . import dashboard
    sv.setup_logging()
    print(f"Pixel Kart Paddock {__version__}: il pannello si apre nel browser. Per fermare tutto chiudi questa finestra.")
    dashboard.serve(sv.Service(), port=a.porta, open_browser=not a.senza_browser)


def cmd_login(a):
    sv.setup_logging(console=False)
    store, d, cfg = tokens.TokenStore(), _db(), settings.load()
    if a.oauth:
        app_id = input("ID app Instagram (Instagram app ID): ").strip()
        redirect = input("URL di reindirizzamento (lo stesso inserito nell'app Meta): ").strip()
        print("\nApri questo link, accedi e autorizza:\n\n  " + g.authorize_url(app_id, redirect) + "\n")
        back = input("Incolla qui l'indirizzo completo della pagina a cui sei arrivato: ").strip()
        code = back.split("code=", 1)[-1].split("&")[0]
        secret = getpass.getpass("Chiave segreta dell'app (non si vede mentre scrivi, non viene salvata): ")
        short = g.exchange_code(app_id, secret, redirect, code)
        long = g.exchange_short_lived(short["access_token"], secret)
        me = sv.login_with_token(long["access_token"], store, d, cfg, expires_in=long.get("expires_in"))
    else:
        tok = getpass.getpass("Incolla la chiave d'accesso (non si vede mentre scrivi) e premi Invio: ")
        me = sv.login_with_token(tok, store, d, cfg)
    print(f"Collegato come @{me.get('username')} ({me.get('account_type', '?')}).")


def cmd_logout(a):
    tokens.TokenStore().clear()
    print("Chiave cancellata da questo computer.")


def cmd_stato(a):
    d = _db()
    ts = tokens.status(tokens.TokenStore().load())
    if not ts.get("logged_in"):
        print("Account: login non fatto")
    elif ts["days_left"] is None:
        print(f"Account: @{ts['username']}, chiave " + ("senza scadenza" if ts["expiry_known"] else
                                                        "valida (scadenza non indicata da Meta)"))
    else:
        print(f"Account: @{ts['username']}, chiave valida ancora {int(ts['days_left'])} giorni")
    s = d.stats()
    print(f"Piloti con kart: {s['participants']} (sospesi {s['suspended']}) · commenti letti: {s['comments']}")
    print(f"Da rivedere: {s['open_reviews']} · inviti validi: {s['referrals']} (sospetti {s['referrals_flagged']})")
    print(f"Risposte in coda: {s['replies_queued']} · inviate: {s['replies_sent']}")
    print("Colori: " + ", ".join(f"{IT_COLORS[c]} {n}" for c, n in sorted(s["by_color"].items(), key=lambda x: -x[1])))
    for m in d.active_media():
        print(f"Post {m['ig_media_id']} {m['label'] or ''}: ultimo controllo {m['last_poll_at'] or 'mai'}"
              + (f" · ERRORE {m['last_error']}" if m["last_error"] else ""))
    print(f"Dati: {settings.data_dir()}")


def _client():
    return sv.make_client(tokens.TokenStore(), settings.load())


def cmd_post(a):
    d = _db()
    if a.azione == "elenco":
        for m in _client().media(limit=a.quanti):
            print(f"{m['id']}  {m.get('timestamp', '')[:16]}  {m.get('media_type', ''):14s} {m.get('permalink', '')}")
    elif a.azione == "aggiungi":
        row = sv.add_post(d, _client(), a.rif, label=a.etichetta, episode=a.episodio,
                          registration_open=not a.episodio or a.iscrizioni)
        print(f"Leggo il post {row['ig_media_id']} ({row['label'] or 'senza nome'}).")
    elif a.azione == "togli":
        d.run("UPDATE media_posts SET active = 0 WHERE ig_media_id = ?", a.rif)
        print("Non lo leggo più (i commenti già letti restano).")


def cmd_controlla(a):
    sv.setup_logging()
    d = _db()
    p = pl.Poller(d, _client())
    s = p.run_once(force_full=a.completo)
    print(f"Commenti letti {s['fetched']}, nuovi {s['new']}: " +
          (", ".join(f"{OUTCOMES.get(k, k)} {v}" for k, v in s["outcomes"].items()) or "niente di nuovo"))


def cmd_rivedi(a):
    d = _db()
    items = d.open_reviews()
    if not items:
        print("Niente da rivedere.")
    for it in items:
        det = json.loads(it["details"] or "{}")
        extra = det.get("text") or ", ".join(FLAGS.get(f, f) for f in det.get("flags", [])) or det.get("code", "")
        print(f"[{it['id']}] {REVIEW_KINDS.get(it['kind'], it['kind'])} · @{det.get('username', '')}: {extra}"
              f"   azioni: {', '.join(rules.REVIEW_ACTIONS.get(it['kind'], ('dismiss',)))}")


def cmd_risolvi(a):
    rules.resolve_review(_db(), a.id, a.azione, color=a.colore, code=a.codice, note=a.nota)
    print("Fatto.")


def cmd_kart(a):
    d = _db()
    p = rules.add_manual(d, a.username, a.colore, note=a.nota)
    print(f"Kart #{d.kart_of(p['id'])['kart_number']:03d} dato a @{p['username']} ({IT_COLORS[a.colore]}).")


def cmd_pilota(a):
    d = _db()
    p = _participant(d, a.username)
    if a.azione == "sospendi":
        rules.set_status(d, p["id"], "suspended", note=a.nota)
    elif a.azione == "riattiva":
        rules.set_status(d, p["id"], "registered", note=a.nota)
    elif a.azione in ("like", "follow"):
        rules.mark_checked(d, p["id"], a.azione, a.nota)
    p = d.participant(p["id"])
    k = d.kart_of(p["id"])
    print(f"@{p['username']} · kart #{k['kart_number']:03d} {IT_COLORS[k['color']]} · {p['status']} · codice "
          f"{p['referral_code']} · like {p['like_status']} · follow {p['follow_status']}")


def cmd_risposte(a):
    d = _db()
    if a.invia:
        out = pl.Poller(d, _client()).send_replies(limit=a.max)
        print(f"Inviate {out['sent']}, non riuscite {out['failed']}, saltate {out['skipped']}, restano {out['left']}.")
    else:
        for r in d.q("SELECT * FROM replies WHERE status IN ('queued', 'failed') ORDER BY id"):
            print(f"[{r['id']}] {r['status']}: {r['message']}")


def cmd_esporta(a):
    for k, p in export.export_all(_db(), a.cartella).items():
        print(f"{k:18s} {p}")


def cmd_importa(a):
    """Comments saved as JSON (a list, or {'data': [...]}) as if they came from the API: for tests and recovery."""
    d = _db()
    m = d.one("SELECT * FROM media_posts WHERE ig_media_id = ?", a.post) or d.add_media(a.post, label=a.post)
    raw = json.load(open(a.file, encoding="utf-8"))
    items = raw.get("data", raw) if isinstance(raw, dict) else raw
    new = 0
    for c in items:
        for r in (c.pop("replies", None) or {}).get("data", []):
            new += rules.ingest(d, m, r, parent_id=c["id"])
        new += rules.ingest(d, m, c)
    counts = rules.process_pending(d)
    print(f"Importati {new} commenti nuovi: " + ", ".join(f"{OUTCOMES.get(k, k)} {v}" for k, v in counts.items()))


def cmd_prova(a):
    p = colors.parse(a.testo)
    out = {"color": "colore", "ambiguous": "più colori", "soft": "solo emoji", "none": "nessun colore"}[p.status]
    print(f"{out}: " + (IT_COLORS.get(p.color, "") if p.color else ", ".join(IT_COLORS[c] for c in p.candidates)))
    if p.codes:
        print("codici invito: " + ", ".join(f"{c} ({'valido' if v else 'con un errore'})" for c, v in p.codes))


def cmd_diagnosi(a):
    tok = getpass.getpass("Incolla la chiave da controllare (non si vede mentre scrivi): ")
    for k, v in sv.diagnose(tok):
        print(f"{k:32s} {v}")


def cmd_backup(a):
    print(sv.backup() or "Nessun database da copiare.")


def build_parser():
    ap = argparse.ArgumentParser(prog="paddock", description="Pixel Kart Paddock: iscrizioni dai commenti Instagram.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", metavar="comando")

    s = sub.add_parser("avvia", aliases=["start"], help="apre il pannello e legge i commenti (uso normale)")
    s.add_argument("--porta", type=int, default=8765)
    s.add_argument("--senza-browser", action="store_true")
    s.set_defaults(fn=cmd_avvia)
    s = sub.add_parser("login", help="collega l'account Instagram con la chiave d'accesso")
    s.add_argument("--oauth", action="store_true", help="accesso con ID app e chiave segreta invece della chiave")
    s.set_defaults(fn=cmd_login)
    sub.add_parser("logout", help="cancella la chiave da questo computer").set_defaults(fn=cmd_logout)
    sub.add_parser("stato", aliases=["status"], help="riepilogo").set_defaults(fn=cmd_stato)

    s = sub.add_parser("post", help="post da leggere: elenco | aggiungi LINK | togli ID")
    s.add_argument("azione", choices=["elenco", "aggiungi", "togli"])
    s.add_argument("rif", nargs="?", default="")
    s.add_argument("--etichetta")
    s.add_argument("--episodio", type=int)
    s.add_argument("--iscrizioni", action="store_true", help="apri le iscrizioni anche su un post di episodio")
    s.add_argument("--quanti", type=int, default=15)
    s.set_defaults(fn=cmd_post)

    s = sub.add_parser("controlla", aliases=["poll"], help="legge i commenti una volta")
    s.add_argument("--completo", action="store_true", help="rilegge tutti i commenti, non solo i nuovi")
    s.set_defaults(fn=cmd_controlla)
    sub.add_parser("rivedi", aliases=["review"], help="elenco dei casi da decidere").set_defaults(fn=cmd_rivedi)
    s = sub.add_parser("risolvi", help="decide un caso: risolvi ID AZIONE [--colore X] [--codice X] [--nota X]")
    s.add_argument("id", type=int)
    s.add_argument("azione", choices=sorted({x for v in rules.REVIEW_ACTIONS.values() for x in v}))
    s.add_argument("--colore", choices=colors.COLORS)
    s.add_argument("--codice")
    s.add_argument("--nota")
    s.set_defaults(fn=cmd_risolvi)

    s = sub.add_parser("kart", help="dà un kart a mano: kart NOMEUTENTE COLORE")
    s.add_argument("username")
    s.add_argument("colore", choices=colors.COLORS)
    s.add_argument("--nota")
    s.set_defaults(fn=cmd_kart)
    s = sub.add_parser("pilota", help="pilota NOMEUTENTE [sospendi|riattiva|like|follow] [--nota X]")
    s.add_argument("username")
    s.add_argument("azione", nargs="?", choices=["mostra", "sospendi", "riattiva", "like", "follow"], default="mostra")
    s.add_argument("--nota")
    s.set_defaults(fn=cmd_pilota)

    s = sub.add_parser("risposte", aliases=["replies"], help="risposte in coda; --invia per pubblicarle")
    s.add_argument("--invia", action="store_true")
    s.add_argument("--max", type=int)
    s.set_defaults(fn=cmd_risposte)
    s = sub.add_parser("esporta", aliases=["export"], help="roster.json e file CSV")
    s.add_argument("--cartella")
    s.set_defaults(fn=cmd_esporta)
    s = sub.add_parser("importa", help="importa commenti da un file JSON")
    s.add_argument("file")
    s.add_argument("--post", required=True, help="ID del post a cui appartengono")
    s.set_defaults(fn=cmd_importa)
    s = sub.add_parser("prova", help="prova il riconoscimento colori su un testo")
    s.add_argument("testo")
    s.set_defaults(fn=cmd_prova)
    sub.add_parser("backup", help="copia del database").set_defaults(fn=cmd_backup)
    sub.add_parser("diagnosi", help="cosa dice Meta di una chiave (senza mostrarla)").set_defaults(fn=cmd_diagnosi)
    return ap


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):                     # Windows consoles: usernames and emoji
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = build_parser()
    a = ap.parse_args(argv)
    if not getattr(a, "fn", None):
        ap.print_help()
        return 0
    try:
        a.fn(a)
    except (rules.ActionError, sv.LoginError, LookupError) as e:
        print(f"Errore: {e}", file=sys.stderr)
        return 1
    except g.TokenError:
        print("Errore: Instagram non accetta la chiave d'accesso. Rifai il login.", file=sys.stderr)
        return 1
    except g.GraphError as e:
        print(f"Errore da Instagram: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0
