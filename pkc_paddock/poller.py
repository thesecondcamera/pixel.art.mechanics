"""Reads comments from Instagram on a schedule, registers karts, sends replies, records the Reel's totals.

Instagram does not send comment events for Reels reliably to every app, so the paddock polls:
  * every `interval_seconds`: the newest comments of each watched post, stopping at the first page with
    nothing new (cheap: usually one call per post);
  * every `full_sweep_minutes`: every comment and reply again (catches replies inside old threads and comments
    that were hidden or un-hidden);
  * every `metrics_minutes`: likes, comments and insights of each post (collective engagement).
When the app's API budget runs high the interval grows; when Instagram says "rate limited" it waits as long
as Instagram asks.
"""
from __future__ import annotations

import json
import logging
import threading
from datetime import timedelta

from . import graph as g, rules, settings

log = logging.getLogger("pkc_paddock.poller")


def _due(last, minutes) -> bool:
    if not last:
        return True
    return settings.parse_time(settings.now()) - settings.parse_time(last) >= timedelta(minutes=minutes)


class Poller:
    def __init__(self, db, client: g.Graph, cfg=None):
        self.db, self.client = db, client
        self.cfg = cfg or settings.load()
        self.lock = threading.Lock()

    # ------------------------------------------------------------------ comments
    def poll_media(self, media, full=False) -> dict:
        start = settings.now()
        run = self.db.run("INSERT INTO poll_runs(media_post_id, mode, started_at) VALUES(?, ?, ?)", media["id"],
                          "full" if full else "new", start).lastrowid
        fetched = new = 0
        error = None
        try:
            page_new, seen_in_page = 0, 0
            for c in self.client.comments(media["ig_media_id"]):
                fetched += 1
                is_new = rules.ingest(self.db, media, c)
                new += is_new
                if c.get("parent_id"):
                    continue
                # incremental mode: comments come newest first; 50 known top-level comments in a row = caught up
                seen_in_page = 0 if is_new else seen_in_page + 1
                if not full and seen_in_page >= 50:
                    break
        except g.GraphError as e:
            error = str(e)
            raise
        finally:
            self.db.run("UPDATE poll_runs SET finished_at = ?, fetched = ?, new = ?, error = ? WHERE id = ?",
                        settings.now(), fetched, new, error, run)
            self.db.run("UPDATE media_posts SET last_poll_at = ?, last_error = ? WHERE id = ?", start, error,
                        media["id"])
            if full and not error:
                self.db.run("UPDATE media_posts SET last_sweep_at = ? WHERE id = ?", start, media["id"])
        return {"fetched": fetched, "new": new}

    # ------------------------------------------------------------------ metrics
    def snapshot_metrics(self, media):
        m = self.client.metrics(media["ig_media_id"])
        self.db.run("INSERT INTO engagement_snapshots(media_post_id, fetched_at, like_count, comments_count, metrics) "
                    "VALUES(?, ?, ?, ?, ?)", media["id"], settings.now(), m.get("like_count"),
                    m.get("comments_count"), json.dumps({"insights": m.get("insights", {}),
                                                         "errors": m.get("insight_errors", [])}))
        self.db.run("UPDATE media_posts SET last_metrics_at = ?, permalink = COALESCE(permalink, ?), "
                    "media_type = COALESCE(media_type, ?) WHERE id = ?", settings.now(), m.get("permalink"),
                    m.get("media_type"), media["id"])
        return m

    # ------------------------------------------------------------------ replies
    def send_replies(self, limit=None, ids=None) -> dict:
        """Post queued replies, at most `max_per_hour` in any hour. ids: only these reply rows."""
        rc = self.cfg["replies"]
        hour_ago = settings.iso(settings.parse_time(settings.now()) - timedelta(hours=1))
        budget = int(rc.get("max_per_hour", 60)) - self.db.one(
            "SELECT COUNT(*) FROM replies WHERE status = 'sent' AND sent_at >= ?", hour_ago)[0]
        if limit is not None:
            budget = min(budget, limit)
        sql = ("SELECT r.*, c.hidden FROM replies r LEFT JOIN comments c ON c.ig_comment_id = r.post_to "
               "WHERE r.status IN ('queued', 'failed') AND r.attempts < 3")
        args = []
        if ids:
            sql += f" AND r.id IN ({','.join('?' * len(ids))})"
            args = list(ids)
        out = {"sent": 0, "failed": 0, "skipped": 0, "left": 0}
        for r in self.db.q(sql + " ORDER BY r.id", *args):
            if budget <= 0:
                out["left"] += 1
                continue
            if r["hidden"]:
                self.db.run("UPDATE replies SET status = 'skipped', last_error = 'comment hidden' WHERE id = ?", r["id"])
                out["skipped"] += 1
                continue
            try:
                res = self.client.reply(r["post_to"], r["message"])
                self.db.run("UPDATE replies SET status = 'sent', attempts = attempts + 1, sent_at = ?, reply_ig_id = ?, "
                            "last_error = NULL WHERE id = ?", settings.now(), res.get("id"), r["id"])
                out["sent"] += 1
                budget -= 1
            except (g.TokenError, g.RateLimited):
                raise
            except g.GraphError as e:
                self.db.run("UPDATE replies SET status = 'failed', attempts = attempts + 1, last_error = ? WHERE id = ?",
                            str(e)[:300], r["id"])
                out["failed"] += 1
        return out

    # ------------------------------------------------------------------ one round
    def run_once(self, force_full=False, replies=None) -> dict:
        """Poll every watched post once, process new comments, then metrics and replies when due."""
        with self.lock:
            pc = self.cfg["polling"]
            summary = {"posts": 0, "fetched": 0, "new": 0, "outcomes": {}, "replies": None, "metrics": 0}
            for media in self.db.active_media():
                full = force_full or _due(media["last_sweep_at"], pc.get("full_sweep_minutes", 60))
                r = self.poll_media(media, full=full)
                summary["posts"] += 1
                summary["fetched"] += r["fetched"]
                summary["new"] += r["new"]
                counts = rules.process_pending(self.db, self.cfg)
                for k, v in counts.items():
                    summary["outcomes"][k] = summary["outcomes"].get(k, 0) + v
                if _due(media["last_metrics_at"], pc.get("metrics_minutes", 60)):
                    try:
                        self.snapshot_metrics(media)
                        summary["metrics"] += 1
                    except (g.TokenError, g.RateLimited):
                        raise
                    except g.GraphError as e:
                        log.warning("metrics of %s: %s", media["ig_media_id"], e)
            mode = replies if replies is not None else self.cfg["replies"].get("mode", "manual")
            if mode == "auto":
                summary["replies"] = self.send_replies()
            return summary

    def next_interval(self) -> float:
        base = float(self.cfg["polling"].get("interval_seconds", 120))
        if self.client.usage >= 90:
            return max(base, 1800)
        if self.client.usage >= 75:
            return base * 4
        return base

    # ------------------------------------------------------------------ loop
    def watch(self, stop: threading.Event | None = None, on_round=None, on_error=None, token_refresh=None,
              wake: threading.Event | None = None):
        """Poll until `stop` is set. Setting `wake` starts the next round at once ("check now").

        Network trouble and rate limits pause the loop; a bad token or a missing permission end it (raised).
        """
        stop = stop or threading.Event()
        wake = wake or threading.Event()
        failures = 0
        while not stop.is_set():
            wait = self.next_interval()
            try:
                if token_refresh:
                    token_refresh()
                s = self.run_once()
                failures = 0
                if on_round:
                    on_round(s, wait)
            except (g.TokenError, g.PermissionDenied):
                raise
            except g.RateLimited as e:
                wait = max(wait, e.retry_after)
                log.warning("Instagram asks to slow down: next try in %d min", wait // 60)
                if on_error:
                    on_error(e, wait)
            except (g.NetworkError, g.GraphError) as e:
                failures += 1
                wait = min(1800, wait * (2 ** min(failures, 4)))
                log.warning("%s: next try in %d s", e, wait)
                if on_error:
                    on_error(e, wait)
            wake.wait(wait)
            wake.clear()
