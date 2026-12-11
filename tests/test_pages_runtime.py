import unittest
from pathlib import Path
import yaml
from scripts.check_pages_preflight import StrictLoader
from scripts.pages_runtime import require_branch, unique_run, verify_canonical, require_d01_exact, D01_EXACT, valid_probe_run
from scripts.pages_contract import parse_probe, parse_direct_static_request, parse_deploy_request
from scripts.check_pages_preflight import inspect_workflow


class PagesRuntimeTest(unittest.TestCase):
    def test_hourly_output_names_and_existing_denials(self):
        import os
        import tempfile
        from unittest.mock import patch
        from scripts.pages_runtime import put_output
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            with patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}):
                put_output("target", "W01_APP")
                put_output("project_sha256", "a" * 64)
                put_output("sha256", "b" * 64)
                expected = "target=W01_APP\nproject_sha256=" + "a" * 64 + "\nsha256=" + "b" * 64 + "\n"
                self.assertEqual(output.read_text(), expected)
                for key, value in (("other1", "x"), ("sha256_extra", "x"),
                                   ("SHA256", "x"), ("bad-key", "x"),
                                   ("bad=key", "x"), ("bad\nkey", "x"),
                                   ("", "x"), ("sha256", "x\ninjected=y"),
                                   ("project_sha256", "x\ninjected=y"),
                                   ("target", "x\ninjected=y")):
                    with self.subTest(key=key, value=value):
                        with self.assertRaisesRegex(ValueError, "OUTPUT_SHAPE"):
                            put_output(key, value)
                        self.assertEqual(output.read_text(), expected)

    def test_d01_module_import_is_not_cli_and_inventory_is_checked(self):
        import tempfile
        from scripts.pages_runtime import verify_d01_public_files
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            verifier = root / "verifyPagesAccess.mjs"
            site = root / "site"
            site.mkdir()
            verifier.write_text("""
if (process.argv[1]?.endsWith('verifyPagesAccess.mjs')) process.exitCode = 2;
export function publicFiles(site) {
  if (process.env.CLOUDFLARE_API_TOKEN || process.env.GH_TOKEN) throw Error('bad environment');
  if (!site.endsWith('/site')) throw Error('bad argument');
  return ['index.html'];
}
""")
            verify_d01_public_files(verifier, site, {"index.html": b"ok"})
            with self.assertRaisesRegex(ValueError, "D01_OWNING_PUBLIC_FILES_INVENTORY"):
                verify_d01_public_files(verifier, site, {"robots.txt": b"wrong"})
            verifier.write_text("export function publicFiles() { throw Error('unexpected public file'); }")
            with self.assertRaisesRegex(ValueError, "D01_OWNING_PUBLIC_FILES_FAILED"):
                verify_d01_public_files(verifier, site, {"index.html": b"ok"})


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
             "latest_stage": {"status": "success"}, "is_skipped": False,
             "deployment_trigger": {"type": "ad_hoc", "metadata": {"commit_hash": sha, "branch": "main"}}}}
        self.assertEqual(verify_canonical(p, sha), "fixture-123")
        with self.assertRaises(ValueError):
            verify_canonical(p, "b"*40)
        p["canonical_deployment"]["environment"] = "preview"
        with self.assertRaises(ValueError):
            verify_canonical(p, sha)


    def test_dedicated_workflow_isolated_credentials(self):
        root = Path(__file__).resolve().parents[1]
        p = root / ".github/workflows/pages-owner-deploy.yml"
        data = yaml.load(p.read_text(), Loader=StrictLoader)
        self.assertEqual(set(data["on"]), {"issue_comment"})
        self.assertEqual(data["on"]["issue_comment"]["types"], ["created"])
        self.assertEqual(set(data["jobs"]), {"prepare", "deploy", "public-readback"})
        self.assertIn("s03-pages-nonmatching-",data["concurrency"]["group"])
        self.assertIn("VF-S03-PAGES-V1 ",data["concurrency"]["group"])
        self.assertEqual(data["concurrency"]["cancel-in-progress"],"false")
        for name, job in data["jobs"].items():
            self.assertIn("refs/heads/main", job["if"])
            self.assertIn("github.run_attempt == 1", job["if"])
            self.assertIn("github.event.issue.number == 4764", job["if"])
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
        self.assertEqual(inspect_workflow(p)["failures"], [])

    def test_dedicated_readonly_probe_has_no_upload(self):
        p = Path(__file__).resolve().parents[1] / ".github/workflows/pages-readonly-probe.yml"
        data = yaml.load(p.read_text(), Loader=StrictLoader)
        self.assertIn("s03-pages-nonmatching-",data["concurrency"]["group"])
        self.assertIn("s03-pages-readonly",data["concurrency"]["group"])
        self.assertIn("VF-S03-PAGES-READONLY-V1 ",data["concurrency"]["group"])
        job = data["jobs"]["readonly"]
        self.assertIn("refs/heads/main", job["if"])
        self.assertIn("VF-S03-PAGES-READONLY-V1 ", job["if"])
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


    def test_readonly_exact_target_and_successful_main_run(self):
        sha = "e" * 40
        with self.assertRaisesRegex(ValueError,"DEV01_PUBLIC_PAGES_RETIRED"):
            parse_probe("VF-S03-PAGES-READONLY-V1 TARGET=D01 CONTROL=" + sha)
        q = parse_probe("VF-S03-PAGES-READONLY-V1 TARGET=W01 CONTROL=" + sha)
        self.assertEqual(q["target"], "W01")
        with self.assertRaises(ValueError):
            parse_probe("VF-S03-PAGES-READONLY-V1 TARGET=W01_DEV CONTROL=" + sha)
        with self.assertRaises(ValueError):
            parse_probe("VF-S03-PAGES-READONLY-V1 TARGET=W01 CONTROL=" + sha + " ACTION=deploy")
        run = {"head_sha": sha, "event": "issue_comment", "status": "completed", "conclusion": "success",
               "run_attempt": 1, "actor": {"id": 211045687}, "triggering_actor": {"id": 211045687},
               "display_title": "VF-S03-PAGES-READONLY-V1 W01 comment-1"}
        self.assertTrue(valid_probe_run(run, q))
        for patch in ({"head_sha": "f"*40}, {"conclusion": "failure"}, {"run_attempt": 2},
                      {"display_title": "VF-S03-PAGES-READONLY-V1 D01 comment-1"}):
            self.assertFalse(valid_probe_run({**run, **patch}, q))

    def test_direct_static_request_has_no_release_prerequisite(self):
        body=("VF-S03-PAGES-V1 TARGET=W01_DEV ACTION=deploy VERSION=0.1.5 "
              "SOURCE="+"a"*40+" TREE="+"b"*40+" BYTES=1347492 SHA256="+"c"*64+
              " HOLD="+"d"*40+" GOV="+"e"*40+" OWNING="+"f"*40+
              " CONTROL="+"1"*40+" PROJECT_SHA256="+"2"*64)
        q=parse_direct_static_request(body)
        self.assertEqual(q["delivery_mode"],"retained-static")
        self.assertEqual(q["pages_project"],"vf-dev")
        self.assertEqual(q["asset_name"],"vf-dev-site-dev-v0.1.5.zip")
        self.assertNotIn("release",q)
        self.assertNotIn("asset",q)
        self.assertNotIn("pr",q)
        with self.assertRaises(ValueError):
            parse_deploy_request(body)
        with self.assertRaises(ValueError):
            parse_direct_static_request(body.replace("TARGET=W01_DEV", "TARGET=W01_APP"))
        for changed in (body.replace(" TARGET=W01_DEV "," TARGET=W01 "),
                        body+" RELEASE=1", body.replace(" BYTES=1347492 "," BYTES=0 ")):
            with self.assertRaises(ValueError):
                parse_direct_static_request(changed)

    def test_dedicated_workflow_tampering_is_denied(self):
        import tempfile
        original = Path(__file__).resolve().parents[1] / ".github/workflows/pages-readonly-probe.yml"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / original.name
            path.write_bytes(original.read_bytes() + b"\n# unreviewed modification\n")
            self.assertIn("DEDICATED_WORKFLOW_BLOB_DRIFT", inspect_workflow(path)["failures"])


class Web01RenameIdentityTest(unittest.TestCase):
    def test_canonical_repository_old_and_new_exact_id(self):
        from unittest.mock import patch, call
        from scripts.pages_runtime import canonical_repository
        for name in ("llhzx2018/site-products", "llhzx2018/site-web"):
            row = dict(id=1482052934, full_name=name, private=True, default_branch="main")
            with patch("scripts.pages_runtime.gh", side_effect=[row,row]) as gh:
                self.assertEqual(canonical_repository("llhzx2018/site-products"),name)
                self.assertEqual(gh.call_args_list,[call("repositories/1482052934"),call("repos/"+name)])
            with patch("scripts.pages_runtime.gh", side_effect=[row,{**row,"full_name":"llhzx2018/other"}]):
                with self.assertRaises(ValueError): canonical_repository("llhzx2018/site-products")

    def test_identity_denial_no_fallback(self):
        from unittest.mock import patch
        from scripts.pages_runtime import canonical_repository
        row = dict(id=1482052934, full_name="llhzx2018/site-web", private=True, default_branch="main")
        for bad in ({"id":1},{"full_name":"other/site-web"},{"full_name":"llhzx2018/other"},
                    {"private":False},{"default_branch":"dev"}):
            with patch("scripts.pages_runtime.gh", return_value={**row,**bad}) as gh:
                with self.assertRaises(ValueError): canonical_repository("llhzx2018/site-products")
                self.assertEqual(gh.call_count,1)
        with patch("scripts.pages_runtime.gh", side_effect=ValueError("GITHUB_READ_FAILED")) as gh:
            with self.assertRaises(ValueError): canonical_repository("llhzx2018/site-products")
            self.assertEqual(gh.call_count,1)
        with patch("scripts.pages_runtime.gh") as gh:
            with self.assertRaises(ValueError): canonical_repository("other/site-web")
            gh.assert_not_called()

class Web01ExecutionTest(unittest.TestCase):
    def test_legacy_writer_stops_on_any_app_cutover_authority(self):
        from scripts.pages_runtime import require_legacy_w01_writer
        require_legacy_w01_writer(["S03_WEB01_WRITER_ACTIVE=dev", "", ""])
        for index in range(3):
            docs = ["", "", ""]
            docs[index] = "S03_WEB01_WRITER_ACTIVE=app"
            with self.assertRaisesRegex(ValueError, "WEB01_APP_WRITER_CUTOVER"):
                require_legacy_w01_writer(docs)

    def test_retained_static_mutable_route_denied_before_provider_read(self):
        from unittest.mock import patch
        from scripts import pages_runtime as r
        q={"target":"W01_DEV","delivery_mode":"retained-static"}
        with patch.object(r,"check_handoff",return_value=(q,Path("/nonexistent"))), \
             patch.object(r,"_read_project") as provider:
            with self.assertRaisesRegex(ValueError,"DIRECT_STATIC_FIXED_ADMISSION_REQUIRED"):
                r.deploy()
            provider.assert_not_called()

    def test_wrong_provider_or_rollback_baseline_denied_before_upload(self):
        from unittest.mock import patch
        from scripts import pages_runtime as r
        q={"target":"W01_DEV","pages_project":"vf-dev","source":"a"*40,
           "action":"rollback","from_source":"b"*40,"from_deployment":"fixture-123",
           "to_deployment":"fixture-456","project_sha256":"c"*64,
           "fixed_kind":"deploy","fixed_comment":123}
        project={"id":"fixture-project","canonical_deployment":{}}
        with patch.object(r,"check_handoff",return_value=(q,Path("/nonexistent"))), \
             patch.object(r,"_read_project",return_value=project), \
             patch.object(r,"deployment_inventory"),patch.object(r,"command") as call:
            with self.assertRaisesRegex(ValueError,"WEB01_PROVIDER_PROJECT_DRIFT"): r.deploy()
            call.assert_not_called()
            q["project_sha256"]=r.project_identity(project)
            with self.assertRaises(ValueError): r.deploy()
            call.assert_not_called()
