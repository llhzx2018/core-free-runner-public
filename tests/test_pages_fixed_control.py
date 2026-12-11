import unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from scripts.pages_fixed_control import *
from scripts.check_pages_preflight import inspect_workflow, StrictLoader
import yaml
SHA="a"*40
NOW=datetime(2026,12,7,8,0,tzinfo=timezone.utc)
def comment():
    stamp=(NOW-timedelta(seconds=1)).isoformat()
    return {"id":123,"body":f"{PREFIX} ADMIT TARGET=W01 GOV={SHA} OWNING={SHA} CONTROL={SHA}",
            "user":{"login":OWNER,"id":OWNER_ID},"author_association":"OWNER",
            "issue_url":"https://api.github.com/"+BASE+"/issues/4764","created_at":stamp,"updated_at":stamp}
def rule():
    return {"name":RULESET,"target":"tag","source_type":"Repository","source":REPO,
            "enforcement":"active","bypass_actors":[],"conditions":{"ref_name":{"include":[REF],"exclude":[]}},
            "rules":[{"type":k} for k in ("creation","update","deletion")]}
class FixedControlTest(unittest.TestCase):
    def test_live_owner_binding_and_stale_revoked(self):
        self.assertEqual(fresh(comment(),NOW)[0],"admit")
        for patch in ({"user":{"login":OWNER,"id":1}},{"updated_at":NOW.isoformat()},
                      {"issue_url":"https://api.github.com/"+BASE+"/issues/1"},{"author_association":"MEMBER"}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                fresh({**comment(),**patch},NOW)
        for sec in (-1,3601):
            c=comment();c["created_at"]=c["updated_at"]=(NOW-timedelta(seconds=sec)).isoformat()
            with self.assertRaises(ValueError):fresh(c,NOW)
        for tail in (" "," REF=main"," EXTRA=x"):
            with self.assertRaises(ValueError):parse(comment()["body"]+tail)
    def test_retired_d01_main_router_is_fail_closed(self):
        for mode in ("ADMIT", "PROBE", "SYNC"):
            body=f"{PREFIX} {mode} TARGET=D01 GOV={SHA} OWNING={SHA} CONTROL={LEGACY_SOURCE}"
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError,"DEV01_PUBLIC_PAGES_RETIRED"):
                parse(body)
        with self.assertRaisesRegex(ValueError,"DEV01_PUBLIC_PAGES_RETIRED"):
            selected_tag({"target":"D01","control":LEGACY_SOURCE})
        with self.assertRaisesRegex(ValueError,"DEV01_PUBLIC_PAGES_RETIRED"):
            parse(f"{PREFIX} TARGET=D01 ACTION=deploy VERSION=0.8.4 SOURCE={SHA} TREE={SHA} RELEASE=123 ASSET=456 BYTES=789 SHA256="+
                  "b"*64+f" PR=67 GOV={SHA} OWNING={SHA} CONTROL={LEGACY_SOURCE} PROBE=12")

    def test_new_fixed_ingress(self):
        for target in ("W01_APP", "W01_DEV"):
            body = (f"{PREFIX} TARGET={target} ACTION=deploy VERSION=0.1.0 SOURCE={SHA} TREE={SHA}"
                    " RELEASE=123 ASSET=456 BYTES=789 SHA256="+"b"*64+
                    f" PR=27 GOV={SHA} OWNING={SHA} CONTROL={SHA} PROJECT_SHA256="+"c"*64+" PROBE=12")
            mode,q = parse(body)
            self.assertEqual(mode,"deploy")
            self.assertEqual(q["target"], target)
            self.assertEqual(selected_tag(q), TAG)
            with self.assertRaises(ValueError): selected_tag({**q,"control":LEGACY_SOURCE})
            with self.assertRaises(ValueError): parse(body.replace("ACTION=deploy","ACTION=rollback"))
            rollback=body.replace("ACTION=deploy","ACTION=rollback").replace(" PROBE=12"," FROM_DEPLOYMENT=fixture-123 FROM_SOURCE="+"d"*40+" TO_DEPLOYMENT=fixture-456 PROBE=12")
            self.assertEqual(parse(rollback)[1]["to_deployment"],"fixture-456")
            with self.assertRaises(ValueError): parse(rollback.replace("FROM_SOURCE="+"d"*40,"FROM_SOURCE="+SHA))
            self.assertEqual(parse(f"{PREFIX} PROBE TARGET={target} GOV={SHA} OWNING={SHA} CONTROL={SHA}")[1]["target"],target)
            sync=f"{PREFIX} SYNC TARGET={target} GOV={SHA} OWNING={SHA} CONTROL={SHA}"
            if target=="W01_DEV":
                with self.assertRaises(ValueError): parse(sync)
            else:
                self.assertEqual(parse(sync)[0],"sync")

    def test_retained_static_only_on_new_dev_fixed_tag(self):
        probe=f"{PREFIX} STATIC-PROBE TARGET=W01_DEV GOV={SHA} OWNING={SHA} CONTROL={SHA}"
        mode,p=parse(probe)
        self.assertEqual(mode,"probe")
        self.assertEqual(selected_tag(p),DIRECT_TAG)
        body=(f"{PREFIX} TARGET=W01_DEV ACTION=deploy VERSION=0.1.5 SOURCE={SHA} TREE={SHA}"
              " BYTES=1347492 SHA256="+"b"*64+f" HOLD={SHA} GOV={SHA} OWNING={SHA} CONTROL={SHA}"
              " PROJECT_SHA256="+"c"*64+" PROBE=12")
        mode,q=parse(body)
        self.assertEqual(mode,"deploy")
        self.assertEqual(selected_tag(q),DIRECT_TAG)
        self.assertNotIn("release",q)
        self.assertEqual(q["delivery_mode"],p["delivery_mode"])
        for invalid in (probe.replace("W01_DEV","W01_APP"),body.replace("W01_DEV","W01_APP"),
                        body.replace("ACTION=deploy","ACTION=rollback")):
            with self.assertRaises(ValueError):parse(invalid)
        for old in (LEGACY_SOURCE,PREVIOUS_SOURCE,V4_SOURCE,V5_SOURCE):
            with self.assertRaises(ValueError):selected_tag({**q,"control":old})
        direct_rule={**rule(),"name":DIRECT_RULESET,
                     "conditions":{"ref_name":{"include":[DIRECT_REF],"exclude":[]}}}
        stable_ruleset(direct_rule,DIRECT_TAG)
        with self.assertRaises(ValueError):stable_ruleset(rule(),DIRECT_TAG)
        q.update(fixed_kind="deploy",fixed_tree="d"*40)
        self.assertEqual(runtime.web01_fixed_marker(q),"S03_WEB01_DEV_DIRECT_CONTROL="+SHA+":"+"d"*40)
        with self.assertRaises(ValueError):runtime.web01_fixed_marker({**q,"fixed_kind":"sync"})

    def test_tag_rules(self):
        stable_ruleset(rule())
        for patch in ({"enforcement":"disabled"},{"bypass_actors":[{"actor_id":1}]},
                      {"conditions":{"ref_name":{"include":["refs/tags/*"],"exclude":[]}}},
                      {"rules":[{"type":"creation"}]}):
            with self.assertRaises(ValueError):stable_ruleset({**rule(),**patch})
    def test_rename_candidate_does_not_replace_protected_v2(self):
        for target in ("W01",):
            self.assertEqual(selected_tag({"target":target,"control":LEGACY_SOURCE}), LEGACY_TAG)
        self.assertEqual(selected_tag({"target":"W01","control":PREVIOUS_SOURCE}), PREVIOUS_TAG)
        for target in ("W01_APP","W01_DEV"):
            self.assertEqual(selected_tag({"target":target,"control":PREVIOUS_SOURCE}), PREVIOUS_TAG)
            self.assertEqual(selected_tag({"target":target,"control":SHA}), TAG)
        with self.assertRaises(ValueError): selected_tag({"target":"W01","control":SHA})
        with self.assertRaises(ValueError): control_identity(SHA, PREVIOUS_TAG)
        with self.assertRaises(ValueError): control_identity(PREVIOUS_SOURCE, TAG)
        for q in ({"target":"D01","control":SHA}, {"target":"unknown","control":LEGACY_SOURCE},
                  {"target":"W01","control":"main"}):
            with self.assertRaises(ValueError): selected_tag(q)
        legacy={**rule(),"name":LEGACY_RULESET,
                "conditions":{"ref_name":{"include":["refs/tags/"+LEGACY_TAG],"exclude":[]}}}
        stable_ruleset(legacy, LEGACY_TAG)
        with self.assertRaises(ValueError): stable_ruleset(legacy, TAG)
        with self.assertRaises(ValueError): stable_ruleset(rule(), LEGACY_TAG)
        with self.assertRaises(ValueError): control_identity(SHA, LEGACY_TAG)
        with self.assertRaises(ValueError): control_identity(SHA, "main")
    def test_v5_candidate_preserves_exact_v4_binding(self):
        for target in ("W01_APP", "W01_DEV"):
            self.assertEqual(selected_tag({"target":target,"control":V4_SOURCE}), V4_TAG)
        for target in ("W01", "D01"):
            with self.assertRaises(ValueError): selected_tag({"target":target,"control":V4_SOURCE})
        with self.assertRaisesRegex(ValueError,"FIXED_V4_SOURCE"): control_identity(SHA,V4_TAG)
        with self.assertRaisesRegex(ValueError,"FIXED_CONTROL_VERSION"): control_identity(V4_SOURCE,TAG)
        v4_rule = {**rule(), "name":V4_RULESET,
                   "conditions":{"ref_name":{"include":["refs/tags/"+V4_TAG],"exclude":[]}}}
        stable_ruleset(v4_rule,V4_TAG)
        with self.assertRaises(ValueError): stable_ruleset(v4_rule,TAG)
        with self.assertRaises(ValueError): stable_ruleset(rule(),V4_TAG)

    def test_distinct_router_head_and_replay(self):
        title=router_title(123)
        row={"id":5,"head_sha":"c"*40,"repository":{"id":REPO_ID},"head_branch":"main",
             "event":"issue_comment","display_title":title,"run_attempt":1,
             "actor":{"login":OWNER,"id":OWNER_ID},"triggering_actor":{"login":OWNER,"id":OWNER_ID},
             "path":".github/workflows/"+WORKFLOW}
        run_identity(row,5,"issue_comment","main",title,OWNER,OWNER_ID)
        unique({"total_count":1,"workflow_runs":[row]},5,title)
        for patch in ({"run_attempt":2},{"head_branch":TAG},{"actor":{"id":1}},{"display_title":"wrong"}):
            with self.assertRaises(ValueError):run_identity({**row,**patch},5,"issue_comment","main",title,OWNER,OWNER_ID)
        for rows in ([],[row,{**row,"id":6}],[{**row,"run_attempt":2}]):
            with self.assertRaises(ValueError):unique({"total_count":len(rows),"workflow_runs":rows},5,title)
    def test_prewrite_authority_receipt_fail_closed(self):
        require_fresh_receipt("1000",1000)
        require_fresh_receipt("1000",1600)
        for stamp,now in ((None,1000),("",1000),("1000",1601),("1000",999),("1e3",1000)):
            with self.subTest(stamp=stamp,now=now),self.assertRaises(ValueError):
                require_fresh_receipt(stamp,now)
    def test_queue_cancellation_narrow_scope(self):
        c=comment()
        c["body"]="VF-S03-PAGES-READONLY-V1 TARGET=W01 CONTROL="+SHA
        row={"id":5,"repository":{"id":REPO_ID},"event":"issue_comment","head_branch":"main",
             "run_attempt":1,"actor":c["user"],"triggering_actor":c["user"],"head_sha":SHA,
             "path":LEGACY_PROBE,"display_title":"VF-S03-PAGES-READONLY-V1 W01 comment-123","status":"waiting"}
        j={"name":"S03 Cloudflare GET-only","status":"waiting","steps":[]}
        self.assertTrue(queue_candidate(row,[j],c,"b"*40,NOW))
        self.assertFalse(queue_candidate(row,[j],c,SHA,NOW))
        for patch in ({"status":"in_progress"},{"path":LEGACY_DEPLOY},{"run_attempt":2},{"head_branch":TAG}):
            self.assertFalse(queue_candidate({**row,**patch},[j],c,"b"*40,NOW))
        self.assertFalse(queue_candidate(row,[{**j,"steps":[{"name":"started"}]}],c,"b"*40,NOW))
        other={**row,"path":LEGACY_DEPLOY,"display_title":"VF-S03-PAGES-V1 comment-123","status":"pending"}
        self.assertTrue(queue_candidate(other,[],c,SHA,NOW))
        self.assertFalse(queue_candidate(other,[j],c,SHA,NOW))
        self.assertFalse(queue_candidate(other,[],{**c,"body":"VF-S03-PAGES-V1 TARGET=D01"},SHA,NOW))
    def test_actual_workflow_isolation(self):
        p=Path(__file__).resolve().parents[1]/".github/workflows"/WORKFLOW
        data=yaml.load(p.read_text(),Loader=StrictLoader)
        self.assertEqual(set(data["on"]),{"issue_comment","workflow_dispatch"})
        self.assertNotIn("schedule",data["on"])
        self.assertNotIn("hourly-router",data["jobs"])
        self.assertNotIn("schedule-route",p.read_text())
        self.assertIn("s03-pages-nonwriting-",data["concurrency"]["group"])
        self.assertIn("s03-pages-readonly",data["concurrency"]["group"])
        self.assertIn("s03-pages-production",data["concurrency"]["group"])
        self.assertEqual(data["concurrency"]["cancel-in-progress"],"false")
        self.assertEqual(inspect_workflow(p)["failures"],[])
        for name,job in data["jobs"].items():
            raw=str(job)
            if name in ("deploy","readonly","hourly-read","hourly-apply"):
                self.assertEqual(job["environment"],"cloudflare-pages-production")
                self.assertIn(REF,job["if"])
                self.assertNotIn("VF_PRIVATE_READ_TOKEN",raw)
            else:
                self.assertNotIn("environment",job)
                self.assertNotIn("CLOUDFLARE_",raw)
            self.assertNotIn("contents: write",raw)
        self.assertEqual(data["jobs"]["router"]["permissions"]["actions"],"write")
        self.assertNotIn("secrets.",str(data["jobs"]["router"]))
        self.assertEqual(data["jobs"]["prepare"]["needs"],"admission")
        self.assertEqual(data["jobs"]["readonly"]["needs"],"admission")
        for name in ("deploy","hourly-apply"):
            self.assertIn("write-authority",data["jobs"][name]["needs"])
            self.assertIn("AUTHORITY_CHECKED_AT",str(data["jobs"][name]))
        self.assertNotIn("environment",data["jobs"]["write-authority"])
        # Explicit status checks defeat transitive implicit success() skips;
        # cancellation and every selected prerequisite must still fail closed.
        for name in ("deploy", "public-readback", "hourly-apply"):
            job=data["jobs"][name]
            self.assertIn("!cancelled()",job["if"])
            for dep in job["needs"]:
                self.assertIn("needs."+dep+".result == 'success'",job["if"])
        final=data["jobs"]["execution-result"]
        self.assertIn("!cancelled()",final["if"])
        self.assertEqual(set(final["needs"]),{"admission","readonly","prepare","write-authority","deploy","public-readback","hourly-read","hourly-prepare","hourly-apply"})
        self.assertNotIn("secrets.",str(final))

    def test_app_manual_entry_scope_and_live_authority(self):
        from scripts.pages_app_manual import validate_manual_inputs, manual_authority, marker, child_title
        args={"comment_id":"0","router_run":"123","kind":"sync","target":"W01_APP"}
        self.assertEqual(validate_manual_inputs(args),123)
        for invalid in ({"target":"W01_DEV"},{"target":"W01"},{"kind":"deploy"},{"comment_id":"123"},{"router_run":"0"},{"extra":"x"}):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                validate_manual_inputs({**args,**invalid})
        q={"target":"W01_APP","fixed_manual":123,"control":V5_SOURCE,"manual_control":"b"*40,"manual_tree":"c"*40}
        policy=marker(q)+"\nS03_WEB01_APP_MANUAL_ACTIVE=YES\n"
        manual_authority(q,policy,policy,policy)
        for invalid in ("",policy.replace("YES","NO"),policy+marker(q),policy.replace("b"*40,"d"*40)):
            with self.assertRaises(ValueError):
                manual_authority(q,policy,policy,invalid)
        with self.assertRaises(ValueError):
            manual_authority({**q,"target":"W01_DEV"},policy,policy,policy)
        self.assertEqual(child_title(123),PREFIX+" sync W01_APP manual-123")
        root=Path(__file__).resolve().parents[1]/".github/workflows"
        entry=yaml.load((root/MANUAL_WORKFLOW).read_text(),Loader=StrictLoader)
        self.assertEqual(set(entry["on"]),{"workflow_dispatch"})
        self.assertEqual(entry["on"]["workflow_dispatch"],"")
        job=entry["jobs"]["owner-route"]
        for guard in ("refs/heads/main","211045687","github.run_attempt == 1","github.triggering_actor == 'llhzx2018'"):
            self.assertIn(guard,job["if"])
        self.assertNotIn("environment",job)
        self.assertNotIn("secrets.",str(job))
        data=yaml.load((root/WORKFLOW).read_text(),Loader=StrictLoader)
        self.assertIn(MANUAL_REF,data["concurrency"]["group"])
        self.assertIn(DIRECT_REF,data["concurrency"]["group"])
        for name in ("readonly","prepare","write-authority","deploy","public-readback","execution-result"):
            self.assertIn(DIRECT_REF,data["jobs"][name]["if"])
            self.assertIn("inputs.target == 'W01_DEV'",data["jobs"][name]["if"])
        for name in ("hourly-read","hourly-prepare","hourly-apply"):
            self.assertNotIn(DIRECT_REF,data["jobs"][name]["if"])
        for name in ("hourly-read","hourly-prepare","write-authority","hourly-apply","execution-result"):
            self.assertIn(MANUAL_REF,data["jobs"][name]["if"])
        for name in ("deploy","prepare","readonly","public-readback"):
            self.assertNotIn(MANUAL_REF,data["jobs"][name]["if"])

    def test_manual_router_identity_and_writer_inventory(self):
        from unittest.mock import patch
        from scripts.pages_app_manual import router_record, TITLE
        owner_row={"login":OWNER,"id":OWNER_ID}
        row={"id":123,"repository":{"id":REPO_ID},"event":"workflow_dispatch","head_branch":"main",
             "run_attempt":1,"actor":owner_row,"triggering_actor":owner_row,
             "head_sha":SHA,"path":".github/workflows/"+MANUAL_WORKFLOW,
             "display_title":TITLE,"status":"completed","conclusion":"success","created_at":NOW.isoformat()}
        with patch.object(runtime,"gh",return_value=row):
            self.assertEqual(router_record(123,NOW)[0],row)
        for invalid in ({"actor":{"login":OWNER,"id":1}},{"triggering_actor":{"login":"other","id":1}},
                        {"run_attempt":2},{"head_branch":MANUAL_TAG},{"path":".github/workflows/"+WORKFLOW},
                        {"event":"schedule"},{"conclusion":"cancelled"},
                        {"created_at":(NOW-timedelta(seconds=3601)).isoformat()}):
            with patch.object(runtime,"gh",return_value={**row,**invalid}),self.assertRaises(ValueError):
                router_record(123,NOW)
        def inventory_for(workflow, value):
            def respond(path):
                if "/actions/workflows/"+workflow+"/runs?" in path:
                    return {"total_count":1,"workflow_runs":[value]}
                return {"total_count":0,"workflow_runs":[]}
            return respond
        with patch.object(runtime,"gh",side_effect=inventory_for(MANUAL_WORKFLOW,row)):
            no_active_writer(manual_router_id=123)
            with self.assertRaisesRegex(ValueError,"PRODUCTION_WRITER_BUSY"):
                no_active_writer()
            with self.assertRaisesRegex(ValueError,"PRODUCTION_WRITER_BUSY"):
                no_active_writer(manual_router_id=124)
        with patch.object(runtime,"gh",side_effect=inventory_for(WORKFLOW,{**row,"event":"schedule"})):
            with self.assertRaisesRegex(ValueError,"PRODUCTION_WRITER_BUSY"):
                no_active_writer(manual_router_id=123)
        child={**row,"head_branch":MANUAL_TAG,"display_title":PREFIX+" sync W01_APP manual-123"}
        with patch.object(runtime,"gh",side_effect=inventory_for(WORKFLOW,child)):
            with self.assertRaisesRegex(ValueError,"PRODUCTION_WRITER_BUSY"):
                no_active_writer()
        with patch.object(runtime,"gh",return_value={"total_count":1,"workflow_runs":[]}):
            with self.assertRaisesRegex(ValueError,"WRITER_INVENTORY"):
                no_active_writer(manual_router_id=123)
