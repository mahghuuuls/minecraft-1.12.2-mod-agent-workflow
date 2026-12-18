"""Unauthenticated JSON GETs to two publisher APIs. Never follow a redirect."""
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import http.client
import json
import queue
import re
import threading
import time

from catalog_transport import Gap, expect
from model import fingerprint


MAX_BYTES = 2 * 1024 * 1024
MAX_ATTEMPTS = 60
GITHUB = "api.github.com"
MODRINTH = "api.modrinth.com"
ROUTES = {("github", "mahghuuuls/agent-test-toolkit"), ("github", "CleanroomMC/Cleanroom"),
          ("modrinth", "vylTACsh")}


def utc():
    return datetime.now(timezone.utc)


def endpoint(provider, project, url):
    expect((provider, project) in ROUTES, "invalid-route")
    if provider == "github":
        host = GITHUB
        pattern = (r"/repos/" + re.escape(project) +
                   r"/releases(?:/[1-9][0-9]{0,18}/assets)?\?per_page=100&page=(?:[1-9]|10)")
    else:
        host = MODRINTH
        pattern = re.escape(f"/v2/project/{project}/version?loaders=%5B%22forge%22%5D"
                            "&game_versions=%5B%221.12.2%22%5D")
    path = url.removeprefix("https://" + host)
    expect(url == "https://" + host + path and re.fullmatch(pattern, path), "invalid-route")
    return host, path


def unique(pairs):
    expect(len(dict(pairs)) == len(pairs), "duplicate-key")
    return dict(pairs)


def page_links(header):
    if not header:
        return {}
    links = {}
    for part in header.split(","):
        match = re.fullmatch(r'\s*<([^<>\s]+)>;\s*rel="(next|last|first|prev)"\s*', part)
        expect(match and match[2] not in links, "invalid-pagination")
        links[match[2]] = match[1]
    expect("last" not in links or "next" in links, "incomplete-page")
    return links


def fetch(host, path, deadline, expires):
    """Read one bounded response. Recheck the clock after DNS and TLS, before sending."""
    def remaining():
        seconds = min(deadline - time.monotonic(), (expires - utc()).total_seconds())
        expect(seconds > 0, "timeout")
        return seconds

    connection = http.client.HTTPSConnection(host, timeout=remaining())
    try:
        connection.connect()
        connection.sock.settimeout(remaining())
        connection.request("GET", path, headers={"Accept":"application/json",
                           "User-Agent":"mahghuuuls/minecraft-1.12.2-mod-agent-workflow"})
        connection.sock.settimeout(remaining())
        response = connection.getresponse()
        with response:
            if response.status != 200:
                return dict(status=response.status, remaining=response.getheader("X-RateLimit-Remaining"),
                            reset=response.getheader("X-RateLimit-Reset"), retry=response.getheader("Retry-After"))
            mime = response.getheader("Content-Type", "").split(";")[0].strip().lower()
            expect(mime == "application/json" and response.getheader("Content-Encoding", "identity") == "identity",
                   "unexpected-content")
            expect(response.length is None or 0 <= response.length <= MAX_BYTES, "response-too-large")
            raw = bytearray()
            while True:
                timeout = remaining()
                if connection.sock:
                    connection.sock.settimeout(timeout)
                block = response.read1(min(65536, MAX_BYTES + 1 - len(raw)))
                if not block:
                    break
                raw.extend(block)
                expect(len(raw) <= MAX_BYTES, "response-too-large")
            expect(response.length in (0, None), "incomplete-body")
            return dict(status=200, data=raw, link=response.getheader("Link"), etag=response.getheader("ETag"))
    finally:
        connection.close()


def bounded_fetch(host, path, deadline, expires):
    # Socket timeouts alone do not bound name resolution or a slowly delivered header.
    answers = queue.Queue(maxsize=1)
    def run():
        try:
            answers.put(fetch(host, path, deadline, expires))
        except Exception as error:
            answers.put(error)
    threading.Thread(target=run, daemon=True).start()
    try:
        result = answers.get(timeout=max(0, deadline - time.monotonic()))
    except queue.Empty:
        raise Gap("timeout")
    if isinstance(result, Exception):
        raise result
    return result


def retry_delay(event, now):
    try:
        if event.get("retry"):
            value = event["retry"]
            if value.isdecimal():
                return int(value)
            return max(0, int((parsedate_to_datetime(value) - now).total_seconds()) + 1)
        if event.get("reset"):
            return max(0, int(event["reset"]) - int(now.timestamp()))
    except (TypeError, ValueError, OverflowError):
        pass


class Public:
    verify_leaders = True

    def __init__(self, allow, expires):
        self.allow = allow
        self.expires = expires
        self.end = time.monotonic() + 300
        self.calls = []
        self.attempts = Counter()
        self.stopped = {}
        self.retry_after = {}
        self.pages = []
        self.page_attempts = Counter()

    @property
    def now(self):
        return utc()

    def check(self, provider, project):
        if provider == "curseforge":
            raise Gap("manual-review")
        expect((provider, project) in self.allow, "not-authorized")
        expect(self.now < self.expires, "expired")
        expect(time.monotonic() < self.end, "decision-timeout")
        if provider in self.stopped:
            raise Gap(self.stopped[provider])

    def get(self, provider, project, url, remaining=10):
        self.check(provider, project)
        host, path = endpoint(provider, project, url)
        for attempt in range(2):
            self.check(provider, project)
            expect(attempt < remaining, "page-limit")
            expect(self.attempts[provider] < MAX_ATTEMPTS, "provider-limit")
            group = url.partition("?")[0]
            expect(self.page_attempts[group] < 10, "page-limit")
            self.page_attempts[group] += 1
            self.attempts[provider] += 1
            call = dict(provider=provider, method="GET", url=url, at=self.now.isoformat())
            self.calls.append(call)
            start = time.monotonic()
            deadline = min(self.end, start + 15, start + (self.expires - self.now).total_seconds())
            try:
                event = bounded_fetch(host, path, deadline, self.expires)
            except Gap as error:
                call["failure"] = str(error)
                if str(error) == "timeout":
                    self.stopped[provider] = "timeout"
                raise
            except (OSError, http.client.HTTPException):
                call["failure"] = "transport-unavailable"
                if not attempt:
                    continue
                raise Gap("transport-unavailable")
            finally:
                call["elapsedMs"] = round((time.monotonic() - start)*1000)
            self.check(provider, project)
            expect(time.monotonic() < deadline, "timeout")
            status = call["status"] = event["status"]
            if status == 429 or (status == 403 and (event.get("remaining") == "0" or event.get("retry"))):
                self.stopped[provider] = "throttled"
                delay = retry_delay(event, self.now)
                if delay is not None:
                    self.retry_after[provider] = delay
                raise Gap("throttled")
            if not attempt and status in (408, 500, 502, 503, 504):
                continue
            expect(not 300 <= status < 400, "redirect-refused")
            expect(status not in (401,403), "denied")
            expect(status == 200, "unavailable")
            data = event["data"]
            call["bytes"] = len(data)
            expect(len(data) <= MAX_BYTES, "response-too-large")
            body = json.loads(data.decode("utf8"), object_pairs_hook=unique,
                              parse_constant=lambda _:expect(False, "nonfinite-number"))
            expect(isinstance(body, list), "invalid-listing")
            links = page_links(event.get("link"))
            expect(not links or provider == "github", "incomplete-page")
            following = links.get("next")
            call.update(rows=len(body), hasNext=bool(following))
            self.pages.append(dict(route=fingerprint(url), group=fingerprint(url.partition("?")[0]),
                                   validator=fingerprint(event["etag"]) if event.get("etag") else None,
                                   boundary=fingerprint(dict(links=links, rows=len(body)))))
            self.check(provider, project)
            return dict(body=body, next=following, links=links)
