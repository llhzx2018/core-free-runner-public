import unittest
from scripts.pages_runtime import require_branch, unique_run, verify_canonical


class PagesRuntimeTest(unittest.TestCase):
    def test_required_branch_protection(self):
        sha = "a"*40
        branch = {"protected": True, "commit": {"sha": sha}, "protection": {"enabled": True,
                  "required_status_checks": {"enforcement_level": "everyone",
                    "contexts": ["S03 Pages Security Required"],
                    "checks": [{"context": "S03 Pages Security Required", "app_id": 15368}]}}}
        require_branch(branch, sha)
        with self.assertRaises(ValueError):
            require_branch(branch, "b"*40)
        branch["protection"]["required_status_checks"]["checks"][0]["app_id"] = 1
        with self.assertRaises(ValueError):
            require_branch(branch, sha)

    def test_single_comment_run(self):
        run = {"display_title": "VF-S03-PAGES-V1 comment-123", "id": 456,
               "event": "issue_comment", "run_attempt": 1}
        unique_run({"total_count": 1, "workflow_runs": [run]}, 456, 123)
        for rows in ([], [run, {**run, "id": 457}], [{**run, "run_attempt": 2}]):
            with self.assertRaises(ValueError):
                unique_run({"total_count": len(rows), "workflow_runs": rows}, 456, 123)

    def test_canonical_source(self):
        sha = "a"*40
        p = {"canonical_deployment": {"id": "fixture-123", "environment": "production",
             "latest_stage": {"status": "success"},
             "deployment_trigger": {"metadata": {"commit_hash": sha, "branch": "main"}}}}
        self.assertEqual(verify_canonical(p, sha), "fixture-123")
        with self.assertRaises(ValueError):
            verify_canonical(p, "b"*40)
        p["canonical_deployment"]["environment"] = "preview"
        with self.assertRaises(ValueError):
            verify_canonical(p, sha)
