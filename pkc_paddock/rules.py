"""Registration rules: from stored Instagram comments to participants, karts, referrals and replies.

Rules (docs/06_PADDOCK_APP.md has the full table):
  * One account = one kart. The FIRST valid colour an account comments is final.
  * A comment with exactly one colour from an account without a kart registers it: next kart number, the
    username printed on the kart, a personal referral code, a reply queued.
  * More than one colour -> no kart yet, a review item and a reply asking for just one colour.
  * Likes and follows are never checked automatically: every participant starts as 'not_verified'.
  * Comments are processed oldest first, each exactly once. Re-reading the same comments changes nothing.
"""
from __future__ import annotations

import json
import logging
from datetime import timedelta

from . import colors, referral, settings

log = logging.getLogger("pkc_paddock.rules")


# ---------------------------------------------------------------------------------------------- storing
def _author(c: dict):
    f = c.get("from") or {}
    username = f.get("username") or c.get("username") or ""
    uid = f.get("id") or (f"u:{username.lower()}" if username else None)
    return (str(uid) if uid else None), username


def ingest(db, media, c: dict, parent_id: str | None = None) -> bool:
    """Store one comment as received from the Graph API (or an import). Returns True when it is new.

    A comment already stored keeps its outcome; only 'hidden' and the like count are refreshed. When a hidden
    comment is un-hidden before it counted, it is processed again.
    """
    cid = str(c["id"])
    uid, username = _author(c)
    parent = parent_id or (c.get("parent_id") or None)
    hidden = 1 if c.get("hidden") else 0
    old = db.one("SELECT * FROM comments WHERE ig_comment_id = ?", cid)
    if old is None:
        db.run("INSERT INTO comments(ig_comment_id, media_post_id, ig_user_id, username, text, parent_ig_comment_id, "
               "timestamp, hidden, like_count, first_seen_at) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               cid, media["id"] if media else None, uid, username, c.get("text") or "", parent,
               settings.iso(settings.parse_time(c.get("timestamp"))) or settings.now(), hidden,
               c.get("like_count"), settings.now())
        return True
    if hidden != old["hidden"] or c.get("like_count") != old["like_count"]:
        db.run("UPDATE comments SET hidden = ?, like_count = ? WHERE id = ?", hidden, c.get("like_count"), old["id"])
        if hidden and not old["hidden"] and old["outcome"] == "registered":
            db.add_review("registration_hidden", cid, old["participant_id"],
                          {"username": old["username"], "text": old["text"]})
        if not hidden and old["hidden"] and old["outcome"] == "hidden":
            db.run("UPDATE comments SET processed_at = NULL, outcome = NULL, reason = NULL WHERE id = ?", old["id"])
    return False


# ---------------------------------------------------------------------------------------------- processing
OWN_REASON = ("è l'account del campionato: i suoi commenti non danno kart. Per il tuo kart usa «Kart a mano» "
              "nella pagina Piloti")


class Ctx:
    def __init__(self, db, cfg=None, lex=None):
        self.db = db
        self.cfg = cfg or settings.load()
        self.lex = lex or colors.load()
        reg = self.cfg["registration"]
        self.soft_mode = reg.get("soft_emoji", self.lex.options.get("soft_emoji", "review"))
        self.closes_at = settings.parse_time(reg.get("closes_at") or None)
        self.own_ids = {i for i in (db.meta("ig_user_id"), db.meta("ig_id")) if i}
        self.own_username = (db.meta("ig_username") or "").lower()


def process_pending(db, cfg=None, lex=None) -> dict:
    """Process every stored comment not processed yet, oldest first. Returns counts per outcome."""
    ctx = Ctx(db, cfg, lex)
    counts: dict[str, int] = {}
    db.run("UPDATE comments SET reason = ? WHERE outcome = 'own' AND reason IS NULL", OWN_REASON)
    rows = db.q("SELECT c.*, m.role, m.registration_open FROM comments c LEFT JOIN media_posts m "
                "ON m.id = c.media_post_id WHERE c.processed_at IS NULL ORDER BY c.timestamp, c.ig_comment_id")
    for row in rows:
        with db.tx():
            outcome, reason, pid, parsed = _decide(ctx, row)
            db.run("UPDATE comments SET outcome = ?, reason = ?, participant_id = ?, parse = ?, processed_at = ? "
                   "WHERE id = ?", outcome, reason, pid, json.dumps(parsed, ensure_ascii=False) if parsed else None,
                   settings.now(), row["id"])
        counts[outcome] = counts.get(outcome, 0) + 1
    return counts


def _decide(ctx: Ctx, row):
    db = ctx.db
    uid, username = row["ig_user_id"], row["username"] or ""
    if not uid:
        return "no_author", "Instagram non ha detto chi l'ha scritto", None, None
    if uid in ctx.own_ids or (ctx.own_username and username.lower() == ctx.own_username):
        return "own", OWN_REASON, None, None
    if row["hidden"]:
        return "hidden", "nascosto su Instagram", None, None

    p = colors.parse(row["text"], ctx.lex)
    parsed = p.as_dict()
    part = db.participant_by_user(uid) or _link_manual(ctx, uid, username)

    if part is not None:                                              # already has a kart
        _track_username(ctx, part, username)
        if part["status"] != "registered":
            return "suspended", ("pilota sospeso" if part["status"] == "suspended" else "pilota ritirato"), \
                part["id"], parsed
        kart = db.kart_of(part["id"])
        reason = None
        if p.status == "color" and p.color != kart["color"] and row["timestamp"] < part["registered_at"]:
            db.add_review("earlier_color", row["ig_comment_id"], part["id"],
                          {"username": username, "earlier_color": p.color, "kart_color": kart["color"],
                           "text": row["text"]})
            reason = "un commento precedente aveva un altro colore: da rivedere"
        if p.codes and not db.one("SELECT 1 FROM referrals WHERE referee_id = ?", part["id"]):
            if _within_code_window(ctx, part["registered_at"], row["timestamp"]):
                reason = _try_referral(ctx, part, p.codes, row) or reason
        return "engagement", reason, part["id"], parsed

    if row["role"] == "episode" and not row["registration_open"]:
        return "not_registering", "su questo post le iscrizioni non sono aperte", None, parsed
    if ctx.closes_at and settings.parse_time(row["timestamp"]) > ctx.closes_at:
        return "closed", "dopo la chiusura delle iscrizioni", None, parsed

    if p.status == "color":
        part = register(ctx, uid, username, p.color, row)
        return "registered", None, part["id"], parsed
    if p.status == "soft":
        if ctx.soft_mode == "register" and p.color:
            part = register(ctx, uid, username, p.color, row)
            return "registered", "solo emoji", part["id"], parsed
        if ctx.soft_mode == "review" or (ctx.soft_mode == "register" and not p.color):
            db.add_review("soft_emoji", row["ig_comment_id"], None,
                          {"username": username, "text": row["text"], "candidates": p.candidates})
        return "soft", None, None, parsed
    if p.status == "ambiguous":
        db.add_review("ambiguous", row["ig_comment_id"], None,
                      {"username": username, "text": row["text"], "candidates": p.candidates})
        already = db.one("SELECT 1 FROM replies r JOIN comments c ON c.ig_comment_id = r.comment_id "
                         "WHERE r.kind = 'ambiguous' AND c.ig_user_id = ?", uid)
        if not already:
            queue_reply(ctx, row, "ambiguous", None, username=username)
        return "ambiguous", None, None, parsed
    return "no_color", None, None, parsed


def register(ctx: Ctx, uid, username, color, row, actor="auto"):
    """Create the participant and their kart. The caller holds the transaction."""
    db = ctx.db
    code = referral.make_code(taken=db.codes())
    number = db.next_kart_number(int(ctx.cfg["registration"].get("first_kart_number", 1)))
    now = settings.now()
    cur = db.run("INSERT INTO participants(ig_user_id, username, username_history, referral_code, registered_at, "
                 "registration_comment, media_post_id, created_at, updated_at) VALUES(?, ?, '[]', ?, ?, ?, ?, ?, ?)",
                 uid, username, code, row["timestamp"], row["ig_comment_id"], row["media_post_id"], now, now)
    pid = cur.lastrowid
    db.run("INSERT INTO karts(participant_id, kart_number, color, decal_text, assigned_at, assigned_by) "
           "VALUES(?, ?, ?, ?, ?, ?)", pid, number, color, username, now, actor)
    db.audit(actor, "register", "participant", pid, after={"username": username, "kart": number, "color": color,
                                                           "comment": row["ig_comment_id"]})
    part = db.participant(pid)
    log.info("kart #%03d %s -> @%s", number, color, username)

    codes = colors.parse(row["text"], ctx.lex).codes if row["text"] else []
    if not codes:                                                     # a code in an earlier comment counts too
        for c in db.q("SELECT * FROM comments WHERE ig_user_id = ? AND ig_comment_id != ? AND timestamp <= ? "
                      "ORDER BY timestamp DESC", uid, row["ig_comment_id"], row["timestamp"]):
            found = [(x[0], x[1]) for x in referral.find_codes(c["text"])]
            if found and _within_code_window(ctx, c["timestamp"], row["timestamp"]):
                codes = found
                break
    if codes:
        _try_referral(ctx, part, codes, row)
    # earlier "which colour?" items of this account are settled now
    for r in db.q("SELECT q.id FROM review_queue q JOIN comments c ON c.ig_comment_id = q.ig_comment_id "
                  "WHERE q.status = 'open' AND q.kind IN ('ambiguous', 'soft_emoji') AND c.ig_user_id = ?", uid):
        db.run("UPDATE review_queue SET status = 'resolved', resolved_at = ?, resolution = 'registered' WHERE id = ?",
               now, r["id"])
    db.run("UPDATE replies SET status = 'skipped', last_error = 'registered before it was sent' WHERE status = 'queued' "
           "AND kind = 'ambiguous' AND comment_id IN (SELECT ig_comment_id FROM comments WHERE ig_user_id = ?)", uid)
    queue_reply(ctx, row, "registered", part, username=username, kart=number, color=color.upper(), code=code)
    return part


def _within_code_window(ctx, a, b) -> bool:
    ta, tb = settings.parse_time(a), settings.parse_time(b)
    return abs(tb - ta) <= timedelta(hours=float(ctx.cfg["referral"].get("late_code_hours", 24)))


def _link_manual(ctx, uid, username):
    """A participant added by hand (no Instagram id yet) is linked the first time they comment."""
    if not username:
        return None
    r = ctx.db.one("SELECT * FROM participants WHERE (ig_user_id LIKE 'manual:%' OR ig_user_id LIKE 'u:%') "
                   "AND lower(username) = lower(?)", username)
    if r is None or r["ig_user_id"] == uid:
        return r
    ctx.db.run("UPDATE participants SET ig_user_id = ?, updated_at = ? WHERE id = ?", uid, settings.now(), r["id"])
    ctx.db.audit("auto", "link_account", "participant", r["id"], before={"ig_user_id": r["ig_user_id"]},
                 after={"ig_user_id": uid})
    return ctx.db.participant(r["id"])


def _track_username(ctx, part, username):
    if username and username != part["username"]:
        hist = json.loads(part["username_history"] or "[]") + [part["username"]]
        ctx.db.run("UPDATE participants SET username = ?, username_history = ?, updated_at = ? WHERE id = ?",
                   username, json.dumps(hist), settings.now(), part["id"])
        ctx.db.audit("auto", "username_changed", "participant", part["id"], before=part["username"], after=username,
                     note="the kart keeps the name printed at registration")


# ---------------------------------------------------------------------------------------------- referrals
FLAGS_IT = {"burst": "troppi inviti in pochi minuti", "similar_usernames": "nomi utente molto simili",
            "circular": "si sono invitati a vicenda", "cap": "limite di inviti raggiunto",
            "referrer_suspended": "chi invita è sospeso", "code_used_before_it_existed": "codice usato prima che esistesse"}

def _try_referral(ctx: Ctx, referee, codes, row):
    """Attach the first usable code. Returns a short reason for the comment log, or None."""
    db = ctx.db
    if db.one("SELECT 1 FROM referrals WHERE referee_id = ?", referee["id"]):
        return None
    for code, valid in codes:
        if code is None:
            continue
        if not valid:
            db.add_review("referral_bad_code", row["ig_comment_id"], referee["id"],
                          {"username": referee["username"], "code": code, "text": row["text"]})
            return "codice invito scritto male: da rivedere"
        referrer = db.participant_by_code(code)
        if referrer is None:
            db.add_review("referral_unknown_code", row["ig_comment_id"], referee["id"],
                          {"username": referee["username"], "code": code, "text": row["text"]})
            return "codice invito inesistente: da rivedere"
        if referrer["id"] == referee["id"]:
            return "ha scritto il proprio codice invito: ignorato"
        flags = _referral_flags(ctx, referrer, referee, row["timestamp"])
        status = "flagged" if flags else "validated"
        db.run("INSERT INTO referrals(referrer_id, referee_id, code, comment_id, status, flags, created_at) "
               "VALUES(?, ?, ?, ?, ?, ?, ?)", referrer["id"], referee["id"], code, row["ig_comment_id"], status,
               json.dumps(flags), row["timestamp"])
        db.run("UPDATE participants SET referred_by = ?, updated_at = ? WHERE id = ?", referrer["id"], settings.now(),
               referee["id"])
        db.audit("auto", "referral", "participant", referee["id"],
                 after={"referrer": referrer["username"], "status": status, "flags": flags})
        if flags:
            db.add_review("referral_flagged", row["ig_comment_id"], referee["id"],
                          {"username": referee["username"], "referrer": referrer["username"], "flags": flags})
            return f"invito sospetto ({', '.join(FLAGS_IT.get(f, f) for f in flags)}): da rivedere"
        return f"invitato da @{referrer['username']}"
    return None


def _referral_flags(ctx, referrer, referee, at) -> list[str]:
    db, rc = ctx.db, ctx.cfg["referral"]
    flags = []
    if referrer["status"] != "registered":
        flags.append("referrer_suspended")
    if settings.parse_time(referrer["registered_at"]) > settings.parse_time(at):
        flags.append("code_used_before_it_existed")
    if referrer["referred_by"] == referee["id"]:
        flags.append("circular")
    t = settings.parse_time(at)
    since = settings.iso(t - timedelta(minutes=float(rc.get("burst_minutes", 15))))
    recent = db.one("SELECT COUNT(*) FROM referrals WHERE referrer_id = ? AND created_at >= ? AND created_at <= ?",
                    referrer["id"], since, settings.iso(t))[0]
    if recent >= int(rc.get("burst_max", 5)):
        flags.append("burst")
    cap = int(rc.get("max_per_driver", 0) or 0)
    if cap and db.one("SELECT COUNT(*) FROM referrals WHERE referrer_id = ? AND status = 'validated'",
                      referrer["id"])[0] >= cap:
        flags.append("cap")
    n = int(rc.get("similar_prefix", 6))
    name = referee["username"].lower()
    if n and len(name) >= n:
        same = db.one("SELECT COUNT(*) FROM referrals r JOIN participants p ON p.id = r.referee_id "
                      "WHERE r.referrer_id = ? AND substr(lower(p.username), 1, ?) = ?",
                      referrer["id"], n, name[:n])[0]
        if same >= 2:
            flags.append("similar_usernames")
    return flags


# ---------------------------------------------------------------------------------------------- replies
def queue_reply(ctx: Ctx, row, kind, part, **fields):
    rc = ctx.cfg["replies"]
    if rc.get("mode", "manual") == "off" or not rc.get(kind):
        return
    try:
        message = rc[kind].format(**fields)
    except (KeyError, IndexError, ValueError) as e:
        log.error("reply template '%s' is broken: %s", kind, e)
        return
    post_to = row["parent_ig_comment_id"] or row["ig_comment_id"]
    ctx.db.run("INSERT OR IGNORE INTO replies(comment_id, post_to, participant_id, kind, message, created_at) "
               "VALUES(?, ?, ?, ?, ?, ?)", row["ig_comment_id"], post_to, part["id"] if part else None, kind, message,
               settings.now())


# ---------------------------------------------------------------------------------------------- organiser actions
REVIEW_ACTIONS = {
    "ambiguous": ("assign", "dismiss"),
    "soft_emoji": ("assign", "dismiss"),
    "earlier_color": ("set_color", "dismiss"),
    "referral_flagged": ("approve", "reject"),
    "referral_bad_code": ("set_code", "dismiss"),
    "referral_unknown_code": ("set_code", "dismiss"),
    "registration_hidden": ("suspend", "dismiss"),
}


class ActionError(ValueError):
    pass


def resolve_review(db, review_id, action, color=None, code=None, note=None, cfg=None, actor="organiser"):
    ctx = Ctx(db, cfg)
    item = db.one("SELECT * FROM review_queue WHERE id = ?", review_id)
    if item is None:
        raise ActionError(f"no review item {review_id}")
    if item["status"] != "open":
        raise ActionError(f"review item {review_id} is already {item['status']}")
    if action not in REVIEW_ACTIONS.get(item["kind"], ("dismiss",)):
        raise ActionError(f"'{action}' does not apply to a '{item['kind']}' item "
                          f"(use: {', '.join(REVIEW_ACTIONS.get(item['kind'], ('dismiss',)))})")
    row = db.one("SELECT * FROM comments WHERE ig_comment_id = ?", item["ig_comment_id"])
    with db.tx():
        if action == "assign":
            color = _check_color(ctx, color)
            if db.participant_by_user(row["ig_user_id"]):
                raise ActionError(f"@{row['username']} already has a kart")
            part = register(ctx, row["ig_user_id"], row["username"], color, row, actor=actor)
            db.run("UPDATE comments SET outcome = 'registered', participant_id = ?, reason = ? WHERE id = ?",
                   part["id"], f"colore scelto dall'organizzatore: {color}", row["id"])
        elif action == "set_color":
            color = _check_color(ctx, color or json.loads(item["details"]).get("earlier_color"))
            kart = db.kart_of(item["participant_id"])
            db.run("UPDATE karts SET color = ?, assigned_by = ? WHERE id = ?", color, actor, kart["id"])
            db.audit(actor, "set_color", "kart", kart["kart_number"], before=kart["color"], after=color, note=note)
        elif action in ("approve", "reject"):
            r = db.one("SELECT * FROM referrals WHERE referee_id = ?", item["participant_id"])
            status = "validated" if action == "approve" else "rejected"
            db.run("UPDATE referrals SET status = ?, reviewed_at = ?, note = ? WHERE id = ?", status, settings.now(),
                   note, r["id"])
            if status == "rejected":
                db.run("UPDATE participants SET referred_by = NULL WHERE id = ?", item["participant_id"])
            db.audit(actor, f"referral_{action}", "participant", item["participant_id"], before=r["status"],
                     after=status, note=note)
        elif action == "set_code":
            norm = referral.normalise(code or "")
            if not norm or not referral.is_valid(norm) or not db.participant_by_code(norm):
                raise ActionError(f"'{code}' is not the code of a registered driver")
            part = db.participant(item["participant_id"])
            if _try_referral(ctx, part, [(norm, True)], row) is None:
                raise ActionError(f"@{part['username']} already has a referrer")
        elif action == "suspend":
            set_status(db, item["participant_id"], "suspended", note=note, actor=actor)
        db.run("UPDATE review_queue SET status = ?, resolved_at = ?, resolution = ?, note = ? WHERE id = ?",
               "dismissed" if action == "dismiss" else "resolved", settings.now(),
               action + (f":{color}" if color else ""), note, review_id)
        db.audit(actor, "review_" + action, "review", review_id, note=note)


def _check_color(ctx, color):
    if color not in colors.COLORS:
        raise ActionError(f"'{color}' is not one of the colours: {', '.join(colors.COLORS)}")
    return color


def set_status(db, pid, status, note=None, actor="organiser"):
    if status not in ("registered", "suspended", "withdrawn"):
        raise ActionError(f"unknown status {status}")
    part = db.participant(pid)
    if part is None:
        raise ActionError(f"no participant {pid}")
    db.run("UPDATE participants SET status = ?, updated_at = ? WHERE id = ?", status, settings.now(), pid)
    db.audit(actor, "status", "participant", pid, before=part["status"], after=status, note=note)


def mark_checked(db, pid, what, note, actor="organiser"):
    """The organiser looked by hand (e.g. the account follows): recorded as 'manually_checked', never 'verified'."""
    if what not in ("like", "follow"):
        raise ActionError("what must be 'like' or 'follow'")
    part = db.participant(pid)
    if part is None:
        raise ActionError(f"no participant {pid}")
    db.run(f"UPDATE participants SET {what}_status = 'manually_checked', check_note = ?, updated_at = ? WHERE id = ?",
           note, settings.now(), pid)
    db.audit(actor, f"{what}_checked", "participant", pid, note=note)


def add_manual(db, username, color, note=None, cfg=None, actor="organiser"):
    """Give a kart by hand (e.g. someone who asked by DM). Linked to their account when they first comment."""
    ctx = Ctx(db, cfg)
    color = _check_color(ctx, color)
    username = username.strip().lstrip("@").strip().lower()        # Instagram usernames are lower case
    if not username:
        raise ActionError("username missing")
    if db.one("SELECT 1 FROM participants WHERE lower(username) = lower(?)", username):
        raise ActionError(f"@{username} already has a kart")
    row = {"timestamp": settings.now(), "ig_comment_id": f"manual:{settings.now()}:{username}",
           "media_post_id": None, "text": "", "parent_ig_comment_id": None}
    with db.tx():
        part = register(ctx, f"manual:{username.lower()}", username, color, row, actor=actor)
        db.run("DELETE FROM replies WHERE comment_id = ?", row["ig_comment_id"])   # nothing to reply to
        db.audit(actor, "manual_kart", "participant", part["id"], note=note)
    return part
