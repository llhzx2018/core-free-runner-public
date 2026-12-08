from __future__ import annotations

import copy
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from scripts.check_pages_preflight import inspect_workflow, parse_request, validate_event


class PagesPreflightTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
        self.control = "e" * 40
        self.body = ("VF-S03-PAGES-V1 TARGET=W01 ACTION=deploy VERSION=0.8.4 SOURCE=" + "a"*40 +
                     " TREE=" + "b"*40 + " RELEASE=123 ASSET=456 BYTES=789 SHA256=" + "c"*64 +
                     " PR=67 GOV=" + "d"*40 + " OWNING=" + "f"*40 + " CONTROL=" + self.control)
        self.user = {"login": "llhzx2018", "id": 211045687}
        self.event = {"sender": self.user, "action": "created",
                      "issue": {"number": 9, "state": "closed", "pull_request": {}},
                      "comment": {"id": 10, "user": self.user, "author_association": "OWNER",
                                  "body": self.body, "created_at": "2026-12-07T11:55:00Z",
                                  "updated_at": "2026-12-07T11:55:00Z"}}
        self.event["issue"]["pull_request"] = {"url": "fixture"}
        self.ctx = {"repository": "llhzx2018/system-runner-public", "repository_id": 1334918847,
                    "event_name": "issue_comment", "ref": "refs/heads/main", "run_attempt": 1,
                    "actor": "llhzx2018", "triggering_actor": "llhzx2018",
                    "sha": self.control, "live_main": self.control}

    def admit(self, event=None, ctx=None, live=None):
        return validate_event(event or self.event, ctx or self.ctx,
                              live if live is not None else copy.deepcopy(self.event["comment"]),
                              self.now, 9)

    def test_fixed_projects(self):
        self.assertEqual(self.admit()["pages_project"], "vf-app")
        with self.assertRaisesRegex(ValueError,"DEV01_PUBLIC_PAGES_RETIRED"):
            parse_request(self.body.replace("TARGET=W01", "TARGET=D01"))

    def test_arbitrary_targets_and_extra_fields_denied(self):
        for body in (self.body.replace("TARGET=W01", "TARGET=A01"), self.body + " PROJECT=other",
                     self.body + "\n", self.body.replace("ACTION=deploy", "ACTION=sync")):
            with self.subTest(body=body[:60]), self.assertRaises(ValueError):
                parse_request(body)

    def test_context_denials(self):
        for key, value in (("repository_id", 1), ("ref", "refs/heads/feature"),
                           ("event_name", "pull_request_target"), ("event_name", "workflow_call"),
                           ("event_name", "push"), ("run_attempt", 2), ("actor", "other"),
                           ("triggering_actor", "other"), ("live_main", "0"*40)):
            ctx = {**self.ctx, key: value}
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.admit(ctx=ctx)

    def test_owner_numeric_identity(self):
        event = copy.deepcopy(self.event)
        event["sender"]["id"] = 99
        with self.assertRaises(ValueError):
            self.admit(event=event)

    def test_wrong_pr(self):
        event = copy.deepcopy(self.event)
        event["issue"]["number"] = 8
        with self.assertRaises(ValueError):
            self.admit(event=event)

    def test_edited_or_replayed_comment(self):
        for field, value in (("body", self.body + " "), ("updated_at", "2026-12-07T11:56:00Z"), ("id", 11)):
            live = {**self.event["comment"], field: value}
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.admit(live=live)

    def test_expired_and_future_denied(self):
        for stamp in ("2026-12-07T10:59:59Z", "2026-12-07T12:00:01Z"):
            event = copy.deepcopy(self.event)
            event["comment"].update(created_at=stamp, updated_at=stamp)
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                self.admit(event=event, live=event["comment"])

    def scan(self, source):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "fixture.yml"
            path.write_text(source)
            return inspect_workflow(path)

    def test_ordinary_workflow_allowed(self):
        x = self.scan("on: [pull_request, push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n")
        self.assertEqual(x["failures"], [])

    def test_reserved_env_literal_and_quoted_denied(self):
        for text in ("environment: cloudflare-pages-production",
                     "'environment': {name: 'cloudflare-pages-production'}",
                     'environment: "CLOUDFLARE-PAGES-PRODUCTION"'):
            with self.subTest(text=text):
                self.assertTrue(self.scan("on: push\njobs:\n  test:\n    " + text + "\n")["failures"])

    def test_dynamic_environment_denied(self):
        self.assertTrue(self.scan("on: push\njobs:\n  test:\n    environment: \u0024{{ inputs.env }}\n")["failures"])

    def test_reserved_secret_denied(self):
        self.assertTrue(self.scan("on: push\njobs:\n  test:\n    env:\n      TOKEN: \u0024{{ secrets.CLOUDFLARE_API_TOKEN }}\n")["failures"])

    def test_ambiguous_yaml_denied(self):
        with self.assertRaises(ValueError):
            self.scan("on: push\njobs:\n  test:\n    environment: dev\n    environment: prod\n")


if __name__ == "__main__":
    unittest.main()
