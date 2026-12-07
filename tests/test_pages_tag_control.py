import copy
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from scripts.pages_tag_control import (parse, fresh, rule_identity, actual_tag, same_tree,
    single_run, exact_run, title, PREFIX, TAG, REF, CANARY_REF, RULESET, BASE,
    WORKFLOW, REPO, REPO_ID, OWNER, OWNER_ID, BOT, BOT_ID,
    PROOF_SOURCE, PROOF_TREE, mutation_args, rule_rejected)

SHA, TREE = "a"*40, "b"*40
NOW = datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc)
def comment():
    stamp = (NOW - timedelta(seconds=1)).isoformat()
    return {"id": 123, "body": f"{PREFIX} ACTION=prove CONTROL={SHA} TREE={TREE}",
            "user": {"login": OWNER, "id": OWNER_ID}, "author_association": "OWNER",
            "issue_url": "https://api.github.com/" + BASE + "/issues/4764",
            "created_at": stamp, "updated_at": stamp}
def rule():
    return {"name": RULESET, "target": "tag", "source_type": "Repository", "source": REPO,
            "enforcement": "active", "bypass_actors": [],
            "conditions": {"ref_name": {"include": [REF, CANARY_REF], "exclude": []}},
            "rules": [{"type": k} for k in ("creation", "update", "deletion")]}
def run():
    return {"id": 9, "head_sha": SHA, "head_branch": TAG, "event": "workflow_dispatch",
            "display_title": PREFIX + " tag-123", "run_attempt": 1, "path": ".github/workflows/" + WORKFLOW,
            "actor": {"login": BOT, "id": BOT_ID}, "triggering_actor": {"login": BOT, "id": BOT_ID},
            "repository": {"id": REPO_ID}}

class TagProofTest(unittest.TestCase):
    def test_fresh_owner_exact(self):
        self.assertEqual(fresh(comment(), NOW), {"action": "prove", "control": SHA, "tree": TREE})
    def test_invalid_request(self):
        for tail in (" ", " EXTRA=x", "\n", " REF=main"):
            with self.assertRaises(ValueError): parse(comment()["body"] + tail)
        with self.assertRaises(ValueError): parse(comment()["body"].replace("prove", "deploy"))
    def test_owner_and_scope_denials(self):
        for patch in ({"user":{"login":OWNER,"id":1}}, {"author_association":"MEMBER"},
                      {"issue_url":"https://api.github.com/"+BASE+"/issues/1"}, {"id":0}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                fresh({**comment(), **patch}, NOW)
    def test_expired_future_and_revoked(self):
        for seconds in (3601, -1):
            c=comment()
            c["created_at"]=c["updated_at"]=(NOW-timedelta(seconds=seconds)).isoformat()
            with self.assertRaises(ValueError): fresh(c, NOW)
        c=comment(); c["updated_at"]=NOW.isoformat()
        with self.assertRaises(ValueError): fresh(c, NOW)
        with self.assertRaises(ValueError): fresh({}, NOW)
    def test_exact_ruleset(self):
        self.assertEqual(rule_identity(rule()), "NONE")
        r=rule(); del r["bypass_actors"]
        self.assertEqual(rule_identity(r), "NOT_VISIBLE")
        for patch in ({"enforcement":"disabled"}, {"target":"branch"},
                      {"bypass_actors":[{"actor_type":"RepositoryRole","actor_id":5}]},
                      {"rules":[{"type":"creation"},{"type":"update"}]},
                      {"conditions":{"ref_name":{"include":["refs/tags/*"],"exclude":[]}}}):
            with self.subTest(patch=patch), self.assertRaises(ValueError): rule_identity({**rule(),**patch})
    def test_exact_ref_source_tree(self):
        ref={"ref":REF,"object":{"type":"commit","sha":SHA}}
        actual_tag(ref,SHA); same_tree({"sha":SHA,"tree":{"sha":TREE}},SHA,TREE)
        for patch in ({"ref":"refs/heads/main"},{"object":{"type":"tag","sha":SHA}},
                      {"object":{"type":"commit","sha":"c"*40}}):
            with self.assertRaises(ValueError): actual_tag({**ref,**patch},SHA)
        with self.assertRaises(ValueError): same_tree({"sha":SHA,"tree":{"sha":"c"*40}},SHA,TREE)
    def test_run_and_replay(self):
        r=run()
        def check(value): exact_run(value,9,SHA,"workflow_dispatch",PREFIX+" tag-123",BOT,BOT_ID,TAG)
        check(r); single_run({"total_count":1,"workflow_runs":[r]},9,r["display_title"])
        for patch in ({"head_branch":"main"},{"event":"issue_comment"},{"run_attempt":2},{"head_sha":"c"*40},
                      {"actor":{"login":OWNER,"id":OWNER_ID}},{"repository":{"id":1}},{"id":10}):
            with self.subTest(patch=patch), self.assertRaises(ValueError): check({**r,**patch})
        for rows in ([],[r,{**r,"id":10}],[{**r,"run_attempt":2}]):
            with self.assertRaises(ValueError): single_run({"total_count":len(rows),"workflow_runs":rows},9,r["display_title"])
    def test_native_git_only_fixed_nonproduction_refs(self):
        src = "c"*40
        for label, tail in (("CREATE", src+":"+CANARY_REF), ("UPDATE", src+":"+REF),
                            ("DELETE", ":"+REF)):
            args = mutation_args(label, src)
            self.assertEqual(args[-1], tail)
            self.assertEqual(args[-2], "https://github.com/"+REPO+".git")
            self.assertNotIn("refs/heads/main", args)
            if label != "CREATE":
                self.assertIn("--force-with-lease="+REF+":"+PROOF_SOURCE, args)
        for label in ("deploy", "main", "RELEASE"):
            with self.assertRaises(ValueError): mutation_args(label, src)
        for src in (PROOF_SOURCE, "main", "x;command"):
            with self.assertRaises(ValueError): mutation_args("CREATE", src)

    def test_actual_rule_diagnostic_not_generic_denial(self):
        for label, ref in (("CREATE", CANARY_REF), ("UPDATE", REF), ("DELETE", REF)):
            diagnostic = b"remote: error: GH013: Repository rule violations found for " + ref.encode() + b"\n! [remote rejected]"
            self.assertTrue(rule_rejected(1, diagnostic, label))
            self.assertFalse(rule_rejected(0, diagnostic, label))
            self.assertFalse(rule_rejected(1, b"HTTP 422", label))
            self.assertFalse(rule_rejected(1, b"[remote rejected] stale lease "+ref.encode(), label))
            self.assertFalse(rule_rejected(1, b"GH013 [remote rejected] refs/heads/main", label))
            self.assertFalse(rule_rejected(1, b"GH013 "+ref.encode(), label))

    def test_proof_workflow_never_mounts_provider(self):
        raw=(Path(__file__).resolve().parents[1]/".github/workflows/pages-tag-proof.yml").read_text()
        for forbidden in ("environment:", "secrets.", "CLOUDFLARE_", "VF_PRIVATE_READ_TOKEN", "VF_RELEASE_WRITE_TOKEN"):
            self.assertNotIn(forbidden,raw)
        self.assertEqual(raw.count("contents: write"),1)
        self.assertNotIn("create-tag:",raw)
        self.assertEqual(raw.count("actions: write"),1)
