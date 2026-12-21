"""Exports: the roster for the simulator and the renderer, and spreadsheets for the organiser.

roster.json has only what a video needs (kart number, printed name, colour): no Instagram ids, no referral data.
The CSV files open in Excel (UTF-8 with BOM, ';' is not needed because fields are quoted).
"""
from __future__ import annotations

import csv
import json
import os

from . import colors, settings


def roster(db) -> list[dict]:
    lex = colors.load()
    return [{"kart": r["kart_number"], "username": r["decal_text"], "color": r["color"],
             "hex": lex.hex[r["color"]], "registered_at": r["registered_at"]} for r in db.roster()]


def export_all(db, out_dir: str | None = None) -> dict[str, str]:
    out_dir = out_dir or os.path.join(settings.data_dir(), "exports")
    os.makedirs(out_dir, exist_ok=True)
    paths = {}

    p = os.path.join(out_dir, "roster.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"exported_at": settings.now(), "karts": roster(db)}, f, ensure_ascii=False, indent=1)
    paths["roster"] = p

    paths["participants"] = _csv(out_dir, "participants.csv",
        ["kart", "username", "color", "status", "registered_at", "referral_code", "referred_by", "referrals",
         "referrals_flagged", "like", "follow", "check_note", "name_on_kart", "previous_usernames"],
        [[r["kart_number"], r["username"], r["color"], r["status"], r["registered_at"], r["referral_code"],
          r["referrer_username"] or "", r["referrals"], r["referrals_flagged"], r["like_status"], r["follow_status"],
          r["check_note"] or "", r["decal_text"], " ".join(json.loads(r["username_history"] or "[]"))]
         for r in db.roster(include_inactive=True)])

    paths["referrals"] = _csv(out_dir, "referrals.csv",
        ["referrer", "referee", "code", "status", "flags", "at", "note"],
        [[r["referrer"], r["referee"], r["code"], r["status"], " ".join(json.loads(r["flags"])), r["created_at"],
          r["note"] or ""] for r in db.q(
            "SELECT a.username AS referrer, b.username AS referee, r.* FROM referrals r "
            "JOIN participants a ON a.id = r.referrer_id JOIN participants b ON b.id = r.referee_id ORDER BY r.created_at")])

    paths["referral_ranking"] = _csv(out_dir, "referral_ranking.csv",
        ["rank", "username", "kart", "referrals", "flagged"],
        [[i + 1, r["username"], r["kart_number"], r["referrals"], r["referrals_flagged"]]
         for i, r in enumerate(referral_ranking(db))])

    paths["comments"] = _csv(out_dir, "comments.csv",
        ["time", "username", "text", "outcome", "reason", "colour_read", "comment_id", "reply_to"],
        [[r["timestamp"], r["username"], r["text"], r["outcome"] or "pending", r["reason"] or "",
          _colour_read(r["parse"]), r["ig_comment_id"],
          r["parent_ig_comment_id"] or ""] for r in db.q("SELECT * FROM comments ORDER BY timestamp")])
    return paths


def referral_ranking(db):
    """Drivers with validated referrals, most first; on a tie the lower kart number (the earlier driver) first."""
    return sorted((r for r in db.roster() if r["referrals"] > 0), key=lambda r: (-r["referrals"], r["kart_number"]))


def _colour_read(parse_json):
    return (json.loads(parse_json).get("color") or "") if parse_json else ""


def _csv(out_dir, name, header, rows):
    p = os.path.join(out_dir, name)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        w.writerow(header)
        w.writerows(rows)
    return p
