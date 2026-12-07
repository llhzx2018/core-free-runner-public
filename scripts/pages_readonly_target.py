#!/usr/bin/env python3
"""Candidate GET-only Pages target adapter; no provider write capability."""
from __future__ import annotations

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

TARGETS = {"D01": "vf-ui", "W01": "vf-app"}
MAX_RESPONSE = 2 * 1024 * 1024


class Denied(ValueError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _read_project(target, account, token, opener=None):
    # Target never comes from a URL, arbitrary slug or account supplied in an approval.
    slug = TARGETS.get(target)
    if not slug or not re.fullmatch(r"[0-9a-fA-F]{32}", account or "") or not token:
        raise Denied("FIXED_PROJECT_OR_CREDENTIAL_MISSING")
    host = slug + ".pages.dev"
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/pages/projects/{slug}"
    request = Request(url, method="GET", headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/json",
        "User-Agent": "VF-S03-Pages-readonly/1",
    })
    transport = opener if opener is not None else build_opener(NoRedirect())
    try:
        with transport.open(request, timeout=20) as response:
            if response.status != 200 or response.geturl() != url:
                raise Denied("PROVIDER_RESPONSE_DENIED")
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise Denied("PROVIDER_RESPONSE_TOO_LARGE")
        payload = json.loads(raw)
    except HTTPError as error:
        # Never include response body, URL, headers or underlying exception.
        raise Denied(f"PROVIDER_HTTP_{error.code}") from None
    except (URLError, TimeoutError, OSError, ValueError, TypeError):
        raise Denied("PROVIDER_READ_FAILED") from None
    p = payload.get("result") if isinstance(payload, dict) else None
    if not (isinstance(p, dict) and payload.get("success") is True and
            p.get("name") == slug and p.get("subdomain") == host and
            p.get("production_branch") == "main" and "source" in p and p["source"] is None):
        raise Denied("DIRECT_UPLOAD_TARGET_IDENTITY")
    return p


def project_read(target, account, token, opener=None):
    _read_project(target, account, token, opener)
    slug = TARGETS[target]
    return {"target": target, "project": slug, "native_host": slug + ".pages.dev",
            "provider_read": "PASS", "provider_write": "NOT_TESTED"}


def main():
    # Deliberately not wired to any active workflow during PRE_ADOPTION_LOCKED.
    try:
        account = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        token = os.environ.get("CLOUDFLARE_API_TOKEN")
        results = [project_read(target, account, token) for target in TARGETS]
        print(json.dumps(results, sort_keys=True))
        return 0
    except Denied as error:
        print("PAGES_READONLY_DENIED:" + str(error))
        return 1
    except Exception:
        print("PAGES_READONLY_DENIED:UNCLASSIFIED")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
