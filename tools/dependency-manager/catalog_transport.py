"""Bounded in-memory publisher rehearsals. No network or credential lookup."""
from collections import Counter, deque
from datetime import timedelta
import json

from catalog_compare import timestamp
from model import array, fields, fingerprint, identifier, require


class Gap(Exception):
    """Only fixed, local reason codes may reach a report."""


def expect(ok, reason="invalid-listing"):
    if not ok:
        raise Gap(reason)


def positive(value):
    expect(type(value) is int and 0 < value < 2**63)
    return value


class Recording:
    """The controller sets a synthetic clock. The tape only supplies responses."""
    def __init__(self, access, tape, request):
        fields(access, ["schema", "decision", "stage", "start", "expires", "allow"],
               ["simulateKey"])
        self.simulate_key = access.get("simulateKey", False)
        require(type(self.simulate_key) is bool, "only a simulated key flag is accepted")
        require(type(access["schema"]) is int and access["schema"] == 1
                and access["decision"] == request["decision"]
                and access["stage"] == request["stage"], "wrong controller scope")
        self.now = timestamp(access["start"])
        self.expires = timestamp(access["expires"])
        self.end = self.now + timedelta(seconds=300)
        self.allow = set()
        for grant in array(access["allow"]):
            fields(grant, ["provider", "project"])
            if grant["provider"] == "curseforge":
                require(type(grant["project"]) is int and grant["project"] > 0, "invalid project")
            else:
                require(isinstance(grant["project"], str), "invalid project")
            self.allow.add((identifier(grant["provider"]), grant["project"]))
        require(isinstance(tape, dict), "expected response map")
        self.responses = {url:deque(array(items)) for url, items in tape.items()}
        self.calls = []
        self.attempts = Counter()
        self.stopped = {}
        self.retry_after = {}
        self.pages = []

    def check(self, provider, project):
        expect((provider, project) in self.allow, "not-authorized")
        expect(self.now < self.expires, "expired")
        expect(self.now < self.end, "decision-timeout")
        if provider in self.stopped:
            raise Gap(self.stopped[provider])

    def confirm(self, provider, project, pages):
        """Rehearsals require a response for every previously observed route, in order."""
        routes = {fingerprint(url):url for url in self.responses}
        used = Counter()
        for page in pages:
            expect(page["validator"], "missing-validator")
            url = routes.get(page["route"])
            expect(url is not None, "missing-confirmation")
            start = len(self.calls)
            self.get(provider, project, url, 10-used[page["group"]], prior=page)
            used[page["group"]] += len(self.calls) - start

    def get(self, provider, project, url, remaining=10, *, prior=None):
        for attempt in range(2):
            expect(attempt < remaining, "page-limit")
            self.check(provider, project)
            expect(self.attempts[provider] < 60, "provider-limit")
            headers = {"Accept":"application/json"}
            if provider == "curseforge":
                base = f"https://api.curseforge.com/v1/mods/{project}"
                expect(url == base or url.startswith(base + "/files?"), "invalid-route")
                expect(self.simulate_key, "missing-key")
                headers["x-api-key"] = "synthetic-test-key"
            if prior:
                headers["If-None-Match"] = "[recorded validator]"
            self.attempts[provider] += 1
            self.calls.append(dict(method="GET", url=url, headers={
                k:("[redacted]" if k == "x-api-key" else v) for k,v in headers.items()}))
            expect(self.responses.get(url), "missing-response")
            event = self.responses[url].popleft()
            fields(event, ["status"], ["body", "elapsedMs", "next", "retryAfter", "remaining", "etag", "withdrawnProject"])
            delay = event.get("elapsedMs", 0)
            status = event["status"]
            expect(type(delay) is int and delay >= 0 and type(status) is int)
            self.now += timedelta(milliseconds=min(delay, 15000))
            self.check(provider, project)
            if status == 429 or (status == 403 and (
                    event.get("remaining") == 0 or "retryAfter" in event)):
                self.stopped[provider] = "throttled"
                retry = event.get("retryAfter")
                if type(retry) is int and 0 <= retry <= 86400:
                    self.retry_after[provider] = retry
                raise Gap("throttled")
            expect(len(json.dumps(event).encode()) <= 2*1024*1024, "response-too-large")
            if delay > 15000 or status in (408, 500, 502, 503, 504):
                if attempt == 0:
                    continue
                raise Gap("timeout" if delay > 15000 else "unavailable")
            if status == 410 and event.get("withdrawnProject") == project:
                raise Gap("withdrawn")
            tag = event.get("etag")
            if tag is not None:
                expect(isinstance(tag, str) and 0 < len(tag) <= 256, "invalid-validator")
            # Retain only fingerprints. The shared store never supplies a URL or a header.
            page = dict(route=fingerprint(url), validator=fingerprint(tag) if tag else None,
                        boundary=fingerprint({k:event[k] for k in ("next",) if k in event}),
                        group=fingerprint(url.partition("?")[0]))
            if prior is not None:
                expect(status == 304 and "body" not in event and page == prior, "invalid-confirmation")
                self.pages.append(page)
                return
            expect(not 300 <= status < 400, "redirect-refused")
            expect(status not in (401, 403), "denied")
            expect(status == 200, "unavailable")
            self.pages.append(page)
            return event
