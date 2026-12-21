"""Minimal client for the official Instagram API with Instagram Login (graph.instagram.com).

Only what the paddock needs: who am I, my media, the comments of one media (with replies), replying to a comment,
the media's totals and insights. Standard library only.

Never logs the access token: every URL is redacted before it reaches a log line or an exception message.
"""
from __future__ import annotations

import json
import logging
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger("pkc_paddock.graph")

BASE = "https://graph.instagram.com"          # tokens from "API setup with Instagram login" (IGAA...)
FB_BASE = "https://graph.facebook.com"        # tokens from "API setup with Unified login" (EAA..., system user)
RATE_LIMIT_CODES = {4, 17, 32, 613, 80002}
TRANSIENT_CODES = {1, 2}
COMMENT_FIELDS = "id,text,timestamp,username,from,hidden,like_count,parent_id"
_TOKEN_RE = re.compile(r"(access_token|client_secret|code)=[^&\s\"']+")


def redact(s: str) -> str:
    return _TOKEN_RE.sub(r"\1=***", s or "")


class GraphError(Exception):
    def __init__(self, message, code=None, subcode=None, status=None, kind=None):
        super().__init__(redact(message))
        self.code, self.subcode, self.status, self.kind = code, subcode, status, kind


class TokenError(GraphError):
    """The token is expired, revoked or wrong: a person has to log in again."""


class PermissionDenied(GraphError):
    """The app or token lacks a permission (e.g. instagram_business_manage_comments)."""


class RateLimited(GraphError):
    def __init__(self, message, retry_after=900, **kw):
        super().__init__(message, **kw)
        self.retry_after = retry_after


class NetworkError(GraphError):
    pass


class Graph:
    def __init__(self, token, version="v27.0", base=BASE, timeout=30, retries=3, sleep=time.sleep, ig_user_id=None):
        self._token = token if callable(token) else (lambda: token)
        self.ig_user_id = ig_user_id          # needed with Unified login tokens, where /me is not the account
        self.version, self.base, self.timeout, self.retries, self.sleep = version, base.rstrip("/"), timeout, retries, sleep
        self.usage = 0                    # highest % of the app's rate-limit budget used, from the last response
        self.calls = 0
        self.expand_replies = True

    # ------------------------------------------------------------------ transport
    def url(self, path, params=None):
        if path.startswith("http"):
            return path
        q = dict(params or {})
        q["access_token"] = self._token()
        return f"{self.base}/{self.version}/{path.lstrip('/')}?{urllib.parse.urlencode(q)}"

    def request(self, method, path, params=None):
        url = self.url(path, params if method == "GET" else None)
        data = None
        if method == "POST":
            body = dict(params or {})
            body["access_token"] = self._token()
            data = urllib.parse.urlencode(body).encode()
        attempt = 0
        while True:
            attempt += 1
            try:
                return self._once(method, url, data)
            except (NetworkError, _Transient) as e:
                if attempt > self.retries:
                    raise NetworkError(f"{e} (after {attempt} attempts)") from None
                wait = 2 ** attempt
                log.warning("%s; retrying in %ss", e, wait)
                self.sleep(wait)

    def _once(self, method, url, data):
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"User-Agent": "pkc-paddock/1.0", "Accept": "application/json"})
        self.calls += 1
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                self._read_usage(r.headers)
                return json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            self._read_usage(e.headers)
            raw = e.read().decode("utf-8", "replace")
            try:
                err = json.loads(raw).get("error", {})
            except ValueError:
                err = {"message": raw[:300]}
            raise self._classify(e.code, err, e.headers) from None
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
            raise NetworkError(f"network: {getattr(e, 'reason', e)}") from None

    def _classify(self, status, err, headers):
        code, sub = err.get("code"), err.get("error_subcode")
        msg = f"Instagram API error {code}" + (f"/{sub}" if sub else "") + f": {err.get('message', 'unknown')}"
        kw = dict(code=code, subcode=sub, status=status, kind=err.get("type"))
        if code == 190 or status == 401:
            return TokenError(msg, **kw)
        if code in RATE_LIMIT_CODES or status == 429:
            return RateLimited(msg, retry_after=self._regain_seconds(headers), **kw)
        if code == 10 or (isinstance(code, int) and 200 <= code < 300) or status == 403:
            return PermissionDenied(msg, **kw)
        if code in TRANSIENT_CODES or err.get("is_transient") or status >= 500:
            return _Transient(msg, **kw)
        return GraphError(msg, **kw)

    def _read_usage(self, headers):
        if headers is None:
            return
        top = 0
        for name in ("X-Business-Use-Case-Usage", "X-App-Usage"):
            raw = headers.get(name)
            if not raw:
                continue
            try:
                v = json.loads(raw)
            except ValueError:
                continue
            entries = [e for lst in v.values() for e in lst] if name.startswith("X-Business") else [v]
            for e in entries:
                top = max(top, *(int(e.get(k, 0) or 0) for k in ("call_count", "total_cputime", "total_time")))
        if top or headers.get("X-App-Usage") or headers.get("X-Business-Use-Case-Usage"):
            self.usage = top

    @staticmethod
    def _regain_seconds(headers):
        try:
            v = json.loads(headers.get("X-Business-Use-Case-Usage") or "{}")
            minutes = max(int(e.get("estimated_time_to_regain_access", 0) or 0) for lst in v.values() for e in lst)
            if minutes > 0:
                return minutes * 60
        except (ValueError, AttributeError, TypeError):
            pass
        return 900

    def get(self, path, **params):
        return self.request("GET", path, params)

    def post(self, path, **params):
        return self.request("POST", path, params)

    def pages(self, path, max_pages=None, **params):
        """Yield the 'data' items of every page, following paging.next. Stops early when the caller stops."""
        page = self.get(path, **params)
        n = 1
        while True:
            yield from page.get("data", [])
            nxt = (page.get("paging") or {}).get("next")
            if not nxt or (max_pages and n >= max_pages):
                return
            page = self.request("GET", nxt)
            n += 1

    # ------------------------------------------------------------------ endpoints
    def me(self):
        return self.get("me", fields="id,user_id,username,account_type,name")

    def assigned_accounts(self):
        """Unified login: the Instagram accounts this system-user token may act for."""
        return self.get("me/assigned_instagram_accounts", fields="id,username").get("data", [])

    def debug_token(self, token):
        """Expiry and permissions of a graph.facebook.com token (expires_at 0 = never)."""
        return self.get("debug_token", input_token=token).get("data", {})

    def media(self, limit=25):
        out = []
        try:
            it = self.pages(f"{self.ig_user_id or 'me'}/media",
                            fields="id,media_type,permalink,timestamp,like_count,comments_count",
                            limit=min(limit, 50))
            for m in it:
                out.append(m)
                if len(out) >= limit:
                    break
        except GraphError as e:
            if e.code != 100:
                raise
            out = list(self.pages(f"{self.ig_user_id or 'me'}/media", max_pages=1,
                                  fields="id,permalink,timestamp"))[:limit]
        return out

    def comments(self, media_id):
        """Every comment of a media, newest first, each followed by its replies (with parent_id set).

        Asks for replies inside the same request; if this API version refuses that, fetches each thread's
        replies separately (costs one call per comment).
        """
        if self.expand_replies:
            fields = f"{COMMENT_FIELDS},replies{{{COMMENT_FIELDS}}}"
            try:
                for c in self.pages(f"{media_id}/comments", fields=fields, limit=50):
                    yield from self._with_replies(c)
                return
            except GraphError as e:
                if e.code != 100:
                    raise
                log.warning("replies cannot be expanded (%s): fetching them per comment", e)
                self.expand_replies = False
        for c in self.pages(f"{media_id}/comments", fields=COMMENT_FIELDS, limit=50):
            yield c
            for r in self.pages(f"{c['id']}/replies", fields=COMMENT_FIELDS):
                r.setdefault("parent_id", c["id"])
                yield r

    def _with_replies(self, c):
        replies = (c.pop("replies", None) or {}).get("data", [])
        yield c
        for r in replies:
            r.setdefault("parent_id", c["id"])
            yield r

    def reply(self, comment_id, message):
        return self.post(f"{comment_id}/replies", message=message)

    def metrics(self, media_id):
        """Totals of one media (likes and comments) plus whatever insights the API gives for it."""
        out = dict(self.get(media_id, fields="like_count,comments_count,media_type,permalink"))
        insights, errors = {}, []
        for metric in ("views", "reach", "likes", "comments", "shares", "saved", "total_interactions"):
            try:
                r = self.get(f"{media_id}/insights", metric=metric)
                for item in r.get("data", []):
                    vals = item.get("values") or [{}]
                    insights[item.get("name", metric)] = vals[0].get("value", item.get("total_value", {}).get("value"))
            except (PermissionDenied, RateLimited, TokenError):
                raise
            except GraphError as e:
                errors.append(f"{metric}: {e}")
        out["insights"] = insights
        if errors:
            out["insight_errors"] = errors
        return out


class _Transient(GraphError):
    pass


# ---------------------------------------------------------------------------------------------- tokens over HTTP
def refresh_long_lived(token, base=BASE, timeout=30):
    """Long-lived tokens (60 days) can be refreshed once they are at least 24 hours old."""
    g = Graph(token, base=base, timeout=timeout)
    return g.request("GET", f"{g.base}/refresh_access_token?" + urllib.parse.urlencode(
        {"grant_type": "ig_refresh_token", "access_token": token}))


def exchange_short_lived(token, app_secret, base=BASE, timeout=30):
    """A 1-hour token from the login flow -> a 60-day token. The app secret is used once and never stored."""
    g = Graph(token, base=base, timeout=timeout)
    return g.request("GET", f"{g.base}/access_token?" + urllib.parse.urlencode(
        {"grant_type": "ig_exchange_token", "client_secret": app_secret, "access_token": token}))


def authorize_url(app_id, redirect_uri, scopes=("instagram_business_basic", "instagram_business_manage_comments",
                                                 "instagram_business_manage_insights")):
    return "https://www.instagram.com/oauth/authorize?" + urllib.parse.urlencode(
        {"client_id": app_id, "redirect_uri": redirect_uri, "response_type": "code", "scope": ",".join(scopes)})


def exchange_code(app_id, app_secret, redirect_uri, code, token_url="https://api.instagram.com/oauth/access_token",
                  timeout=30):
    code = code.strip().split("#")[0]
    data = urllib.parse.urlencode({"client_id": app_id, "client_secret": app_secret, "grant_type": "authorization_code",
                                   "redirect_uri": redirect_uri, "code": code}).encode()
    g = Graph("", timeout=timeout)
    return g._once("POST", token_url, data)
