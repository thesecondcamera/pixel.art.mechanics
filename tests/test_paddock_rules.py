"""Registration rules, referrals, review actions and exports, on an in-memory database."""
import csv
import json

import pytest

from pkc_paddock import db as dbm, export, rules

OWN = "999"


@pytest.fixture
def d():
    x = dbm.DB(":memory:")
    x.set_meta("ig_user_id", OWN)
    x.set_meta("ig_username", "pixel.art.mechanics")
    x.add_media("M1", "Trailer")
    return x


def put(d, cid, minute, uid, name, text, hidden=False, parent=None, media="M1"):
    m = d.one("SELECT * FROM media_posts WHERE ig_media_id = ?", media)
    h, mm = divmod(minute, 60)
    return rules.ingest(d, m, {"id": cid, "timestamp": f"2026-12-20T{10 + h:02d}:{mm:02d}:00+0000",
                               "from": {"id": uid, "username": name}, "text": text, "hidden": hidden},
                        parent_id=parent)


def karts(d):
    return [(r["kart_number"], r["username"], r["color"]) for r in d.roster()]


def test_one_comment_one_kart_first_colour_final(d):
    put(d, "c1", 0, "1", "marco", "red")
    put(d, "c2", 1, "1", "marco", "no wait, blue")
    put(d, "c3", 2, "2", "anna", "🟡")
    assert rules.process_pending(d) == {"registered": 2, "engagement": 1}
    assert karts(d) == [(1, "marco", "red"), (2, "anna", "yellow")]
    p = d.participant_by_user("1")
    assert p["like_status"] == p["follow_status"] == "not_verified"


def test_reprocessing_changes_nothing(d):
    put(d, "c1", 0, "1", "marco", "red")
    rules.process_pending(d)
    assert put(d, "c1", 0, "1", "marco", "red") is False
    assert rules.process_pending(d) == {}
    assert d.one("SELECT COUNT(*) FROM comments")[0] == 1
    assert len(karts(d)) == 1


def test_processing_order_is_by_time_not_arrival(d):
    put(d, "c9", 5, "1", "marco", "blue")
    put(d, "c1", 0, "1", "marco", "red")        # fetched later, written earlier
    rules.process_pending(d)
    assert karts(d) == [(1, "marco", "red")]


def test_late_earlier_comment_goes_to_review(d):
    put(d, "c2", 5, "1", "marco", "blue")
    rules.process_pending(d)
    put(d, "c1", 0, "1", "marco", "red")        # arrives in a later poll but was written first
    rules.process_pending(d)
    (item,) = d.open_reviews()
    assert item["kind"] == "earlier_color"
    rules.resolve_review(d, item["id"], "set_color")
    assert karts(d) == [(1, "marco", "red")]
    assert d.one("SELECT COUNT(*) FROM audit_log WHERE action = 'set_color'")[0] == 1


def test_own_hidden_and_no_colour(d):
    put(d, "c1", 0, OWN, "pixel.art.mechanics", "red")
    put(d, "c2", 1, "1", "spam", "blue", hidden=True)
    put(d, "c3", 2, "2", "fan", "amazing trailer")
    assert rules.process_pending(d) == {"own": 1, "hidden": 1, "no_color": 1}
    assert karts(d) == []
    # un-hidden by the organiser: it counts now
    put(d, "c2", 1, "1", "spam", "blue", hidden=False)
    assert rules.process_pending(d) == {"registered": 1}


def test_hiding_a_registration_comment_asks_for_review(d):
    put(d, "c1", 0, "1", "marco", "red")
    rules.process_pending(d)
    put(d, "c1", 0, "1", "marco", "red", hidden=True)
    (item,) = d.open_reviews()
    assert item["kind"] == "registration_hidden"
    rules.resolve_review(d, item["id"], "suspend", note="spam account")
    assert karts(d) == []
    assert d.participant_by_user("1")["status"] == "suspended"
    assert len(d.roster(include_inactive=True)) == 1


def test_ambiguous_then_single_colour(d):
    put(d, "c1", 0, "1", "giulia", "blu o verde?")
    put(d, "c2", 1, "1", "giulia", "red and black")
    assert rules.process_pending(d) == {"ambiguous": 2}
    assert karts(d) == []
    # one "which colour?" reply per account, not per comment
    assert d.one("SELECT COUNT(*) FROM replies WHERE kind = 'ambiguous'")[0] == 1
    put(d, "c3", 2, "1", "giulia", "verde", parent="c1")
    rules.process_pending(d)
    assert karts(d) == [(1, "giulia", "green")]
    assert d.open_reviews() == []
    assert d.one("SELECT status FROM replies WHERE kind = 'ambiguous'")[0] == "skipped"
    reg = d.one("SELECT * FROM replies WHERE kind = 'registered'")
    assert reg["post_to"] == "c1" and reg["comment_id"] == "c3"


def test_organiser_assigns_colour(d):
    put(d, "c1", 0, "1", "giulia", "blu o verde?")
    rules.process_pending(d)
    (item,) = d.open_reviews()
    with pytest.raises(rules.ActionError):
        rules.resolve_review(d, item["id"], "assign", color="teal")
    rules.resolve_review(d, item["id"], "assign", color="blue")
    assert karts(d) == [(1, "giulia", "blue")]
    assert {r["kind"] for r in d.q("SELECT kind FROM replies WHERE comment_id = 'c1'")} == {"ambiguous", "registered"}
    with pytest.raises(rules.ActionError):
        rules.resolve_review(d, item["id"], "assign", color="red")


def test_soft_emoji_modes(d):
    put(d, "c1", 0, "1", "luca", "❤️")
    rules.process_pending(d)
    assert karts(d) == [] and d.open_reviews()[0]["kind"] == "soft_emoji"
    cfg = rules.settings.load()
    cfg["registration"]["soft_emoji"] = "register"
    put(d, "c2", 1, "2", "sara", "💙💙")
    rules.process_pending(d, cfg)
    assert karts(d) == [(1, "sara", "blue")]


def test_registration_closes(d):
    cfg = rules.settings.load()
    cfg["registration"]["closes_at"] = "2026-12-20T11:00:00+01:00"     # = 10:00 UTC
    put(d, "c1", 0, "1", "early", "red")
    put(d, "c2", 1, "2", "late", "red")
    assert rules.process_pending(d, cfg) == {"registered": 1, "closed": 1}


def test_episode_posts_do_not_register_unless_open(d):
    d.add_media("M2", "Episode 1", role="episode", episode=1, registration_open=False)
    put(d, "c1", 0, "1", "marco", "red")
    put(d, "c2", 1, "1", "marco", "gogogo", media="M2")
    put(d, "c3", 2, "2", "newbie", "blue", media="M2")
    assert rules.process_pending(d) == {"registered": 1, "engagement": 1, "not_registering": 1}


def _code(d, uid):
    return d.participant_by_user(uid)["referral_code"]


def test_referral_in_registration_comment_and_late_code(d):
    put(d, "c1", 0, "1", "marco", "red")
    rules.process_pending(d)
    code = _code(d, "1")
    put(d, "c2", 10, "2", "friend", f"green {code.lower()}")
    put(d, "c3", 20, "3", "other", "gold")
    put(d, "c4", 30, "3", "other", f"forgot my friend's code {code}")       # within 24 h
    put(d, "c5", 40, "4", "early.code", f"code {code}")                       # code first, colour after
    put(d, "c6", 41, "4", "early.code", "pink")
    rules.process_pending(d)
    rows = {r["username"]: r for r in d.roster()}
    assert rows["marco"]["referrals"] == 3
    assert all(rows[u]["referrer_username"] == "marco" for u in ("friend", "other", "early.code"))
    ranking = export.referral_ranking(d)
    assert ranking[0]["username"] == "marco"


def test_late_code_after_window_does_not_count(d):
    put(d, "c1", 0, "1", "marco", "red")
    put(d, "c2", 1, "2", "anna", "blue")
    rules.process_pending(d)
    m = d.one("SELECT * FROM media_posts")
    rules.ingest(d, m, {"id": "c3", "timestamp": "2026-12-22T10:00:00+0000", "from": {"id": "2", "username": "anna"},
                        "text": f"code {_code(d, '1')}"})
    rules.process_pending(d)
    assert d.participant_by_user("2")["referred_by"] is None


def test_self_and_circular_referrals(d):
    put(d, "c1", 0, "1", "marco", "red")
    rules.process_pending(d)
    put(d, "c2", 1, "1", "marco", f"my code {_code(d, '1')}")
    put(d, "c3", 2, "2", "anna", f"blue {_code(d, '1')}")
    rules.process_pending(d)
    assert d.participant_by_user("1")["referred_by"] is None                 # own code ignored
    put(d, "c4", 3, "1", "marco", f"anna's code {_code(d, '2')}")              # A->B then B->A
    rules.process_pending(d)
    r = d.one("SELECT * FROM referrals WHERE referee_id = ?", d.participant_by_user("1")["id"])
    assert r["status"] == "flagged" and "circular" in json.loads(r["flags"])


def test_bad_and_unknown_codes_go_to_review(d):
    put(d, "c1", 0, "1", "marco", "red")
    rules.process_pending(d)
    code = _code(d, "1")
    typo = code[:-1] + ("X" if code[-1] != "X" else "Y")
    put(d, "c2", 1, "2", "anna", f"blue {typo}")
    rules.process_pending(d)
    (item,) = d.open_reviews()
    assert item["kind"] == "referral_bad_code"
    with pytest.raises(rules.ActionError):
        rules.resolve_review(d, item["id"], "set_code", code="PKC-000000")
    rules.resolve_review(d, item["id"], "set_code", code=code)
    assert d.participant_by_user("2")["referred_by"] == d.participant_by_user("1")["id"]


def test_referral_burst_and_similar_names_are_flagged(d):
    put(d, "c0", 0, "1", "boss", "red")
    rules.process_pending(d)
    code = _code(d, "1")
    for i in range(7):
        put(d, f"c{i + 1}", 1 + i, str(10 + i), f"botaccount{i}", f"blue {code}")
    rules.process_pending(d)
    rows = d.q("SELECT r.status, r.flags, p.username FROM referrals r JOIN participants p ON p.id = r.referee_id "
               "ORDER BY r.created_at")
    assert [r["status"] for r in rows[:2]] == ["validated", "validated"]
    assert all(r["status"] == "flagged" for r in rows[2:])
    assert "similar_usernames" in json.loads(rows[2]["flags"])
    assert "burst" in json.loads(rows[-1]["flags"])
    assert d.stats()["referrals"] == 2
    # flagged referrals still give the referee a kart
    assert len(karts(d)) == 8
    item = next(i for i in d.open_reviews() if i["kind"] == "referral_flagged")
    rules.resolve_review(d, item["id"], "approve", note="real friends, checked")
    assert d.stats()["referrals"] == 3


def test_referral_cap(d):
    cfg = rules.settings.load()
    cfg["referral"]["max_per_driver"] = 1
    put(d, "c0", 0, "1", "boss", "red")
    rules.process_pending(d, cfg)
    code = _code(d, "1")
    put(d, "c1", 30, "2", "first", f"blue {code}")
    put(d, "c2", 60, "3", "second", f"pink {code}")
    rules.process_pending(d, cfg)
    assert [r["status"] for r in d.q("SELECT status FROM referrals ORDER BY id")] == ["validated", "flagged"]


def test_manual_kart_links_to_account(d):
    rules.add_manual(d, " @Dm.Friend", "silver", note="asked by DM")
    assert karts(d) == [(1, "dm.friend", "silver")]
    with pytest.raises(rules.ActionError):
        rules.add_manual(d, "dm.friend", "red")
    assert d.one("SELECT COUNT(*) FROM replies")[0] == 0
    put(d, "c1", 0, "77", "dm.friend", "gold")
    assert rules.process_pending(d) == {"engagement": 1}                    # linked, not a second kart
    assert d.participant_by_user("77")["username"] == "dm.friend"
    assert karts(d) == [(1, "dm.friend", "silver")]


def test_username_change_keeps_the_kart(d):
    put(d, "c1", 0, "1", "old.name", "red")
    put(d, "c2", 5, "1", "new.name", "nice")
    rules.process_pending(d)
    p = d.participant_by_user("1")
    assert p["username"] == "new.name" and json.loads(p["username_history"]) == ["old.name"]
    assert d.kart_of(p["id"])["decal_text"] == "old.name"


def test_manual_checks_are_never_called_verified(d):
    put(d, "c1", 0, "1", "marco", "red")
    rules.process_pending(d)
    pid = d.participant_by_user("1")["id"]
    rules.mark_checked(d, pid, "follow", "seen in followers list on 21/12")
    p = d.participant(pid)
    assert p["follow_status"] == "manually_checked" and p["like_status"] == "not_verified"


def test_replies_off(d):
    cfg = rules.settings.load()
    cfg["replies"]["mode"] = "off"
    put(d, "c1", 0, "1", "marco", "red")
    rules.process_pending(d, cfg)
    assert d.one("SELECT COUNT(*) FROM replies")[0] == 0


def test_exports(d, tmp_path):
    put(d, "c1", 0, "1", "marco", "red")
    put(d, "c2", 1, "2", "zoë_ü", "blu")
    rules.process_pending(d)
    paths = export.export_all(d, str(tmp_path))
    roster = json.load(open(paths["roster"], encoding="utf-8"))["karts"]
    assert [(k["kart"], k["username"], k["color"]) for k in roster] == [(1, "marco", "red"), (2, "zoë_ü", "blue")]
    assert set(roster[0]) == {"kart", "username", "color", "hex", "registered_at"}      # no ids, no codes
    raw = open(paths["participants"], "rb").read()
    assert raw.startswith(b"\xef\xbb\xbf")                                               # Excel reads UTF-8
    rows = list(csv.DictReader(open(paths["participants"], encoding="utf-8-sig")))
    assert rows[1]["username"] == "zoë_ü" and rows[0]["follow"] == "not_verified"
