import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from shared_test_comment_request import (OWNER, CONTROL_PR, PREFIX, parse_owner_comment,
    InvalidTask, verify_p07_repository, gov_review_metadata, gov_source_commands)


def request():
    return {
        "schema": "vf-shared-test-job/v1", "task_id": "vf-p02-20261124-comment-01",
        "project": "P12",
        "source": {"repo": "llhzx2018/vf-doc", "sha": "a" * 40, "tree_sha": "b" * 40},
        "test_id": "git-integrity", "kind": "unit", "privacy": "PUBLIC_SAFE",
        "profile": "light", "timeout_seconds": 90, "submitted_at": 1,
        "allow_public_ephemeral": False,
    }


def event(job=None):
    return {
        "action": "created",
        "issue": {"number": CONTROL_PR, "pull_request": {"url": "PR_METADATA_ONLY"}},
        "comment": {"id": 771, "user": {"login": OWNER},
                    "body": PREFIX + json.dumps(job if job is not None else request())},
    }


def admit(e):
    return parse_owner_comment(e, actor=OWNER, triggering_actor=OWNER)


class TestOwnerCommentGateway(unittest.TestCase):
    def test_valid_owner_comment_exact_source_and_safe_metadata(self):
        got = admit(event())
        self.assertEqual(got["repo"], "vf-doc")
        self.assertEqual(got["comment_id"], "771")
        self.assertEqual(got["source_sha"], "a" * 40)
        self.assertEqual(got["tree_sha"], "b" * 40)
        self.assertEqual(got["test_id"], "git-integrity")
        self.assertNotIn("command", got)

    def test_p07_rename_identity(self):
        from unittest.mock import MagicMock
        from urllib.error import HTTPError
        for repo in ("vf-server-ops", "app-server-ops"):
            job = request()
            job["project"] = "P07"
            job["source"]["repo"] = "llhzx2018/" + repo
            self.assertEqual(admit(event(job))["repo"], repo)
            opener = MagicMock()
            response = opener.open.return_value.__enter__.return_value
            response.status = 200
            valid = {"id": 1358100899, "full_name": "llhzx2018/" + repo,
                     "private": True, "default_branch": "main"}
            response.read.return_value = json.dumps(valid).encode()
            verify_p07_repository(repo, "synthetic-test-token", opener=opener)
            self.assertEqual(opener.open.call_args.args[0].full_url,
                             "https://api.github.com/repos/llhzx2018/" + repo)
            for invalid in (dict(valid, id=1), dict(valid, private=False),
                            dict(valid, full_name="llhzx2018/other"),
                            dict(valid, default_branch="other")):
                response.read.return_value = json.dumps(invalid).encode()
                with self.assertRaises(InvalidTask):
                    verify_p07_repository(repo, "synthetic-test-token", opener=opener)
            opener.open.side_effect = HTTPError("https://api.github.com", 301, "redirect", {}, None)
            with self.assertRaises(InvalidTask):
                verify_p07_repository(repo, "synthetic-test-token", opener=opener)
        with self.assertRaises(InvalidTask):
            verify_p07_repository("other", "synthetic-test-token", opener=MagicMock())
        with self.assertRaises(InvalidTask):
            verify_p07_repository("app-server-ops", "", opener=MagicMock())
        job["project"] = "P08"
        with self.assertRaises(InvalidTask):
            admit(event(job))
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/shared-test-on-demand.yml").read_text()
        self.assertIn("P07:app-server-ops", workflow)
        self.assertIn("--verify-p07-repository", workflow)
        self.assertLess(workflow.index("--verify-p07-repository"), workflow.index("Exact private source transient checkout"))

    def test_gov_review_reuses_gateway_and_rejects_cross_project(self):
        j = request()
        j.update(project="GOV01", test_id="gov-source-review")
        j["source"]["repo"] = "llhzx2018/gov-doc"
        self.assertEqual(admit(event(j))["test_id"], "gov-source-review")
        for changes in ({"project": "P12"}, {"test_id": "python-syntax"},
                        {"profile": "heavy"}, {"privacy": "PRIVATE_EVIDENCE"}):
            bad = dict(j, **changes)
            with self.assertRaises(InvalidTask):
                admit(event(bad))
        for key, value in (("repo", "llhzx2018/vf-doc"), ("tree_sha", None)):
            bad = copy.deepcopy(j)
            bad["source"][key] = value
            with self.assertRaises(InvalidTask):
                admit(event(bad))

    def test_gov_exact_pr_and_native_command_guard(self):
        root = "/repos/llhzx2018/gov-doc"
        base, head, tree = "a"*40, "b"*40, "c"*40
        identity = {"id": 1334777792}
        pr = {"number": 9, "state": "open", "user": {"login": OWNER},
              "head": {"sha": head, "repo": identity},
              "base": {"ref": "main", "sha": base, "repo": identity}, "body": "test"}
        responses = {
            root: dict(identity, full_name="llhzx2018/gov-doc", private=True, default_branch="main"),
            root+"/git/ref/heads/main": {"object": {"sha": base}},
            root+"/commits/"+head+"/pulls?per_page=100": [pr],
            root+"/pulls/9": pr,
        }
        def api(method, path):
            self.assertEqual(method, "GET")
            return responses[path]
        self.assertEqual(gov_review_metadata(api, head, tree),
                         {"base": base, "head": head, "tree": tree, "body": "test"})
        for bad in (dict(pr, user={"login": "other"}), dict(pr, base=dict(pr["base"], sha=head)),
                    dict(pr, head=dict(pr["head"], repo={"id": 1})), dict(pr, state="closed")):
            responses[root+"/pulls/9"] = bad
            with self.assertRaises(InvalidTask):
                gov_review_metadata(api, head, tree)
        prefix = "        run: "
        valid = prefix+'python3 -B governance/public-authority/tools/global_closure_lint.py --git-base "$BASE_SHA" --git-head "$HEAD_SHA"'
        unit = prefix+"python3 -B -m unittest discover -s governance/agent -p 'test_repository_entry.py' -v"
        self.assertEqual(gov_source_commands(valid+"\n"+unit+"\n"+valid, base, head)[0][-4:],
                         ["--git-base", base, "--git-head", head])
        self.assertEqual(len(gov_source_commands(valid+"\n"+unit+"\n"+valid, base, head)), 2)
        for bad in ("bash -c echo", "python3 -B /tmp/a.py", "python3 -B governance/agent/a.py ; echo",
                    "python3 -B -m unittest discover -s /tmp -p 'test_a.py' -v", "|"):
            with self.assertRaises(InvalidTask):
                gov_source_commands(prefix+bad, base, head)

    def test_foreign_actor_and_rerun_actor_refused(self):
        with self.assertRaisesRegex(InvalidTask, "COMMENT_OWNER_NOT_VERIFIED"):
            parse_owner_comment(event(), actor="other", triggering_actor=OWNER)
        with self.assertRaisesRegex(InvalidTask, "COMMENT_OWNER_NOT_VERIFIED"):
            parse_owner_comment(event(), actor=OWNER, triggering_actor="other")
        v = event()
        v["comment"]["user"]["login"] = "other"
        with self.assertRaisesRegex(InvalidTask, "COMMENT_OWNER_NOT_VERIFIED"):
            admit(v)

    def test_wrong_issue_not_pr_and_edit_event_refused(self):
        v = event()
        v["issue"]["number"] = CONTROL_PR + 1
        with self.assertRaisesRegex(InvalidTask, "NOT_APPROVED_CONTROL_PR"):
            admit(v)
        v = event()
        v["issue"].pop("pull_request")
        with self.assertRaisesRegex(InvalidTask, "NOT_APPROVED_CONTROL_PR"):
            admit(v)
        v = event()
        v["action"] = "edited"
        with self.assertRaisesRegex(InvalidTask, "COMMENT_EVENT_NOT_CREATED"):
            admit(v)

    def test_private_heavy_ephemeral_and_restore_refused(self):
        for field, value in (("privacy", "PRIVATE_EVIDENCE"), ("privacy", "PRIVATE_SOURCE"),
                             ("profile", "heavy"), ("allow_public_ephemeral", True),
                             ("kind", "install_restore")):
            j = request()
            j[field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(InvalidTask):
                    admit(event(j))

    def test_source_repo_spoof_and_unpinned_tree_refused(self):
        for repo in ("llhzx2018/vf-adops", "attacker/vf-doc"):
            j = request()
            j["source"]["repo"] = repo
            with self.assertRaises(InvalidTask):
                admit(event(j))
        j = request()
        j["source"]["tree_sha"] = None
        with self.assertRaisesRegex(InvalidTask, "EXACT_TREE_REQUIRED"):
            admit(event(j))

    def test_legacy_or_wrong_new_project_denied(self):
        for pid in ("P01", "P02", "P11"):
            j = request()
            j["project"] = pid
            with self.subTest(project=pid), self.assertRaises(InvalidTask):
                admit(event(j))
        j = request()
        j["project"] = "P11"
        j["source"]["repo"] = "llhzx2018/vf-startnew"
        self.assertEqual(admit(event(j))["project"], "P11")

    def test_shell_unknown_fields_and_unknown_test_refused(self):
        j = request()
        j["shell"] = "echo unsafe"
        with self.assertRaisesRegex(InvalidTask, "INVALID_FIELDS"):
            admit(event(j))
        j = request()
        j["test_id"] = "run-any-command"
        with self.assertRaisesRegex(InvalidTask, "PUBLIC_SAFE_ONLY"):
            admit(event(j))

    def test_invalid_json_prefix_length_and_replay_not_created_refused(self):
        v = event()
        v["comment"]["body"] = PREFIX + "not-json"
        with self.assertRaisesRegex(InvalidTask, "INVALID_REQUEST_JSON"):
            admit(v)
        v = event()
        v["comment"]["body"] = "unapproved " + v["comment"]["body"]
        with self.assertRaisesRegex(InvalidTask, "INVALID_REQUEST_BODY"):
            admit(v)
        v = event()
        v["comment"]["body"] += " " * 4000
        with self.assertRaisesRegex(InvalidTask, "INVALID_REQUEST_BODY"):
            admit(v)
        v = event()
        v["comment"]["id"] = 0
        with self.assertRaisesRegex(InvalidTask, "COMMENT_OWNER_NOT_VERIFIED"):
            admit(v)


if __name__ == "__main__":
    unittest.main()
