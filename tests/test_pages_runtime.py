import unittest
from pathlib import Path
import yaml
from scripts.check_pages_preflight import StrictLoader
from scripts.pages_runtime import require_branch, unique_run, verify_canonical, require_d01_exact, D01_EXACT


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


    def test_locked_template_isolated_credentials(self):
        root = Path(__file__).resolve().parents[1]
        p = root / "ops/pages/pages-owner-deploy.yml"
        data = yaml.load(p.read_text(), Loader=StrictLoader)
        self.assertEqual(set(data["on"]), {"issue_comment"})
        self.assertEqual(data["on"]["issue_comment"]["types"], ["created"])
        self.assertEqual(set(data["jobs"]), {"prepare", "deploy", "public-readback"})
        for name, job in data["jobs"].items():
            self.assertEqual(job["if"], "$" + "{{ false }}")
            if name != "deploy":
                self.assertNotIn("environment", job)
                self.assertNotIn("CLOUDFLARE_", str(job))
            else:
                self.assertEqual(job["environment"], "cloudflare-pages-production")
                self.assertNotIn("VF_PRIVATE_READ_TOKEN", str(job))
                secret_steps = [s for s in job["steps"] if "CLOUDFLARE_" in str(s)]
                self.assertEqual(len(secret_steps), 1)
                self.assertEqual(secret_steps[0]["run"], "python3 -B -m scripts.pages_runtime deploy")
            for step in job["steps"]:
                if "uses" in step:
                    self.assertRegex(step["uses"], r"^[^@]+@[a-f0-9]{40}$")
        self.assertFalse((root / ".github/workflows/pages-owner-deploy.yml").exists())

    def test_locked_readonly_probe_has_no_upload(self):
        p = Path(__file__).resolve().parents[1] / "ops/pages/pages-readonly-probe.yml"
        data = yaml.load(p.read_text(), Loader=StrictLoader)
        job = data["jobs"]["readonly"]
        self.assertEqual(job["if"], "$" + "{{ false }}")
        self.assertEqual(job["environment"], "cloudflare-pages-production")
        self.assertNotIn("wrangler", p.read_text().lower())
        self.assertNotIn("VF_PRIVATE_READ_TOKEN", p.read_text())


    def test_d01_alternative_cannot_escape_exact_adopted_case(self):
        require_d01_exact(dict(D01_EXACT))
        for key, value in D01_EXACT.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                require_d01_exact({**D01_EXACT, key: str(value) + "changed"})
        with self.assertRaises(ValueError):
            require_d01_exact({})
