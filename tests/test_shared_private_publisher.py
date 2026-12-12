import copy
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import shared_private_publisher as p

H = "a" * 40
DATA = b"synthetic-retained-original"


def req(project="APP101", version="1.2.3"):
    return dict(action="issue", project=project, version=version, source=H,
                tree="b"*40, hold="c"*40, hold_tree="d"*40, gov="e"*40,
                owning="f"*40, control="1"*40,
                assets=[dict(path="private-hold/"+n, blob=p.blob(DATA),
                             bytes=len(DATA), sha256=p.sha(DATA))
                        for n in sorted(p.names(project, version))],
                proofs=[dict(repo="SYS03", run=1, job=2, head=H, attempt=1, step="actual test")])


def parse(q):
    return p.validate(p.PREFIX + json.dumps(q))


class RequestTests(unittest.TestCase):
    def test_profiles_are_version_independent(self):
        for project in p.PROFILES:
            for version in ("0.1.0", "12.34.567"):
                self.assertEqual(parse(req(project, version))["version"], version)

    def test_reject_unapproved_targets(self):
        for project in ("APP04", "APP05", "WEB01", "P03", "SYS02", "llhzx2018/other"):
            q=req(); q["project"]=project
            with self.assertRaises(ValueError):
                parse(q)

    def test_strict_request_fields_and_duplicate_keys(self):
        for field in ("source","hold_tree","gov","owning","proofs","assets"):
            q=req(); del q[field]
            with self.assertRaises(ValueError):
                parse(q)
        q=req(); q["owner_authorized"]=True
        with self.assertRaises(ValueError):
            parse(q)
        with self.assertRaises(ValueError):
            p.validate(p.PREFIX+'{"action":"issue","action":"issue"}')

    def test_exact_asset_inventory_paths_and_hashes(self):
        for field,value in (
            ("path","../release.zip"),("path","private-hold/native-pass.log"),
            ("path","private-hold/../RELEASE_PROVENANCE.json"),
            ("path","https://example.com/asset"),("bytes",True),
            ("bytes",p.MAX_FILE+1),("blob","a"*39),("sha256","f"*63)):
            q=req(); q["assets"][0][field]=value
            with self.subTest(field=field,value=value), self.assertRaises(ValueError):
                parse(q)
        q=req(); q["assets"].pop()
        with self.assertRaises(ValueError):
            parse(q)
        q=req(); q["assets"].append(q["assets"][0])
        with self.assertRaises(ValueError):
            parse(q)

    def test_verify_only_is_read_only_and_needs_no_product_proof(self):
        q = req()
        q["action"] = "verify"
        q["proofs"] = []
        self.assertEqual(parse(q), q)
        q = req()
        q["proofs"] = []
        with self.assertRaisesRegex(ValueError, "PROOF_COUNT"):
            parse(q)
        q = req()
        q["integrated_source"] = "2"*40
        with self.assertRaisesRegex(ValueError, "REQUEST_FIELDS"):
            parse(q)

    def test_probe_is_distinct_and_read_only(self):
        q=dict(action="probe",projects=["APP07","APP101","DEV02"],gov=H,control=H)
        self.assertEqual(parse(q),q)
        for change in (dict(projects=["APP04"]),dict(projects=["APP07","APP07"]),dict(assets=[])):
            with self.assertRaises(ValueError):
                parse(dict(q,**change))
        with self.assertRaisesRegex(ValueError,"READ_ONLY_OPERATION"):
            p.ReadOnly().call("repos/fixture",method="POST",data={})
        with self.assertRaisesRegex(ValueError,"READ_ONLY_OPERATION"):
            p.ReadOnly().upload("fixture",1,"a",DATA)

    def test_owner_gate_and_replay(self):
        stamp=dt.datetime.now(dt.timezone.utc).isoformat()
        c=dict(id=1,user=dict(id=p.OID,login=p.OWNER),author_association="OWNER",
               body=p.PREFIX+json.dumps(req()),created_at=stamp,updated_at=stamp)
        event=dict(action="created",repository=dict(id=p.RID,full_name=p.REPO),
                   sender=c["user"],comment=c,issue=dict(number=1,title=p.ANCHOR,
                   state="closed",pull_request={"url":"x"}))
        env=dict(GITHUB_REPOSITORY=p.REPO,GITHUB_REPOSITORY_ID=str(p.RID),
                 GITHUB_EVENT_NAME="issue_comment",GITHUB_ACTOR=p.OWNER,
                 GITHUB_ACTOR_ID=str(p.OID),GITHUB_TRIGGERING_ACTOR=p.OWNER,
                 GITHUB_REF="refs/heads/main",GITHUB_RUN_ATTEMPT="1",
                 GITHUB_WORKFLOW_REF=p.REPO+"/.github/workflows/"+p.WORKFLOW+"@refs/heads/main",
                 GITHUB_SHA="1"*40,GITHUB_WORKFLOW_SHA="1"*40)
        self.assertEqual(p.context(event,env)[0],req())
        for k,v in (("GITHUB_RUN_ATTEMPT","2"),("GITHUB_REF","refs/heads/other"),
                    ("GITHUB_ACTOR_ID","999"),("GITHUB_WORKFLOW_SHA","f"*40)):
            with self.assertRaises(ValueError):
                p.context(event,dict(env,**{k:v}))
        for k,v in (("updated_at","changed"),("author_association","MEMBER"),
                    ("user",dict(id=2,login=p.OWNER))):
            bad=copy.deepcopy(event); bad["comment"][k]=v
            with self.assertRaises(ValueError):
                p.context(bad,env)
        bad=copy.deepcopy(event); bad["action"]="edited"
        with self.assertRaises(ValueError):
            p.context(bad,env)
        old=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(hours=2)).isoformat()
        bad=copy.deepcopy(event);bad["comment"].update(created_at=old,updated_at=old)
        with self.assertRaisesRegex(ValueError,"STALE_GO"):
            p.context(bad,env)

    def test_registry_scope_is_not_just_repository_name(self):
        repo,rid,proto,_=p.profile("APP101")
        row=dict(repository=repo,repository_id=rid,project_id=proto,visibility="private",
                 expected_default_branch="main",lifecycle="ACTIVE",route_status="CURRENT_ROUTE",
                 source_class="VF_OWNED")
        p.registry_scope({"repositories":[row]},"APP101")
        for k,v in (("repository_id",rid+1),("visibility","public"),("lifecycle","HISTORICAL"),
                    ("repository","llhzx2018/other"),("project_id","P01")):
            with self.assertRaises(ValueError):
                p.registry_scope({"repositories":[dict(row,**{k:v})]},"APP101")


class BlobTests(unittest.TestCase):
    def test_exact_git_blob_and_wrong_identity(self):
        q=req(); a=q["assets"][0]
        class API:
            mode="100644"
            def call(self,path,**kw):
                if path.endswith("/git/trees/"+q["hold_tree"]):
                    return dict(sha=q["hold_tree"],truncated=False,tree=[
                        dict(path="private-hold",sha="2"*40,type="tree",mode="040000")])
                if path.endswith("/git/trees/"+"2"*40):
                    return dict(sha="2"*40,truncated=False,tree=[
                        dict(path=p.file_name(a),sha=a["blob"],type="blob",mode=self.mode,size=len(DATA))])
                return dict(sha=a["blob"],size=len(DATA),encoding="base64",
                            content=p.base64.b64encode(DATA).decode())
        api=API()
        self.assertEqual(p.read_blob(api,"llhzx2018/app-wp-theme",q["hold_tree"],a),DATA)
        for k,v in (("sha256","a"*64),("blob","b"*40),("bytes",len(DATA)+1)):
            with self.assertRaises(ValueError):
                p.read_blob(api,"llhzx2018/app-wp-theme",q["hold_tree"],dict(a,**{k:v}))
        api.mode="120000"
        with self.assertRaisesRegex(ValueError,"REGULAR_GIT_FILE"):
            p.read_blob(api,"llhzx2018/app-wp-theme",q["hold_tree"],a)
        with patch.object(p,"tree_entry",return_value=dict(sha=a["blob"],size=len(DATA))), \
             patch.object(api,"call",return_value=dict(sha=a["blob"],size=len(DATA),encoding="base64",
                     content=p.base64.b64encode(b"X"*len(DATA)).decode())):
            with self.assertRaisesRegex(ValueError,"GIT_BLOB_BYTES"):
                p.read_blob(api,"llhzx2018/app-wp-theme",q["hold_tree"],a)


class IntegrationAPI:
    def __init__(self, q):
        self.q = q
        self.main = q.get("integrated_source", q["source"])
        self.status = "ahead"
        self.merge_base = q["source"]
        self.ahead_by = 1
        self.behind_by = 0
        self.truncated = False
        self.before = [
            dict(path="VERSION", sha="4"*40, type="blob", mode="100644", size=7),
            dict(path="src/VERSION.txt", sha="5"*40, type="blob", mode="100644", size=7),
            dict(path="docs/authority/CURRENT.md", sha="6"*40, type="blob", mode="100644", size=20),
            dict(path="src/app.php", sha="7"*40, type="blob", mode="100644", size=100),
        ]
        self.after = self.before + [dict(path=".github/workflows/vf-native-update.yml",
            sha="8"*40, type="blob", mode="100644", size=100)]

    def call(self, path, **kw):
        if path.endswith("/git/ref/heads/main"):
            return dict(object=dict(sha=self.main))
        if "/git/commits/" in path:
            commit = path.rsplit("/", 1)[1]
            if commit == self.q["source"]:
                return dict(sha=commit, tree=dict(sha=self.q["tree"]))
            if commit == self.q.get("integrated_source", self.q["source"]):
                return dict(sha=commit, tree=dict(sha=self.q.get("integrated_tree", self.q["tree"])))
            raise AssertionError(commit)
        if "/compare/" in path:
            return dict(status=self.status, ahead_by=self.ahead_by, behind_by=self.behind_by,
                        merge_base_commit=dict(sha=self.merge_base), too_large=False)
        if "/git/trees/" in path:
            tree = path.split("/git/trees/", 1)[1].split("?", 1)[0]
            if tree == self.q["tree"]:
                return dict(sha=tree, truncated=self.truncated, tree=self.before)
            if tree == self.q.get("integrated_tree", self.q["tree"]):
                return dict(sha=tree, truncated=self.truncated, tree=self.after)
            raise AssertionError(tree)
        raise AssertionError(path)


class IntegratedIdentityTests(unittest.TestCase):
    def dual(self):
        q = req("APP01")
        q["integrated_source"] = "2"*40
        q["integrated_tree"] = "3"*40
        return q

    def test_exact_main_default_remains_unchanged(self):
        q = req("APP01")
        api = IntegrationAPI(q)
        p.main_identity(api, p.profile("APP01")[0], q)

    def test_approved_merged_original_source_accepts_only_workflow_addition(self):
        q = self.dual()
        api = IntegrationAPI(q)
        p.main_identity(api, p.profile("APP01")[0], q)

    def test_unmerged_and_diverged_sources_are_rejected(self):
        q = self.dual()
        api = IntegrationAPI(q)
        api.status = "diverged"
        with self.assertRaisesRegex(ValueError, "ORIGINAL_SOURCE_NOT_MERGED"):
            p.main_identity(api, p.profile("APP01")[0], q)
        api.status = "ahead"
        api.merge_base = "9"*40
        with self.assertRaisesRegex(ValueError, "ORIGINAL_SOURCE_NOT_MERGED"):
            p.main_identity(api, p.profile("APP01")[0], q)

    def test_product_source_diff_is_rejected(self):
        q = self.dual()
        api = IntegrationAPI(q)
        api.after = [dict(x) for x in api.after]
        row = next(x for x in api.after if x["path"] == "src/app.php")
        row["sha"] = "9"*40
        with self.assertRaisesRegex(ValueError, "INTEGRATION_DIFF_NOT_WHITELISTED"):
            p.main_identity(api, p.profile("APP01")[0], q)

    def test_version_and_authority_drift_are_rejected(self):
        q = self.dual()
        for path, reason in (("VERSION", "INTEGRATION_VERSION_DRIFT"),
                             ("docs/authority/CURRENT.md", "INTEGRATION_AUTHORITY_DRIFT")):
            api = IntegrationAPI(q)
            api.after = [dict(x) for x in api.after]
            next(x for x in api.after if x["path"] == path)["sha"] = "9"*40
            with self.assertRaisesRegex(ValueError, reason):
                p.main_identity(api, p.profile("APP01")[0], q)

    def test_diff_truncation_and_main_drift_fail_closed(self):
        q = self.dual()
        api = IntegrationAPI(q)
        api.truncated = True
        with self.assertRaisesRegex(ValueError, "INTEGRATION_DIFF_TRUNCATED"):
            p.main_identity(api, p.profile("APP01")[0], q)
        api = IntegrationAPI(q)
        api.main = "9"*40
        with self.assertRaisesRegex(ValueError, "MAIN_DRIFT"):
            p.main_identity(api, p.profile("APP01")[0], q)

    def test_unlisted_extra_diff_is_rejected(self):
        q = self.dual()
        api = IntegrationAPI(q)
        api.after.append(dict(path="tests/new_test.py", sha="9"*40, type="blob",
                              mode="100644", size=10))
        with self.assertRaisesRegex(ValueError, "INTEGRATION_DIFF_NOT_WHITELISTED"):
            p.main_identity(api, p.profile("APP01")[0], q)

    def test_original_package_blob_tampering_is_rejected(self):
        q = req("APP01")
        asset = q["assets"][0]
        class TamperedBlob:
            def call(self, path, **kw):
                if path.endswith("/git/trees/" + q["hold_tree"]):
                    return dict(sha=q["hold_tree"], truncated=False, tree=[
                        dict(path="private-hold", sha="2"*40, type="tree", mode="040000")])
                if path.endswith("/git/trees/" + "2"*40):
                    return dict(sha="2"*40, truncated=False, tree=[dict(
                        path=p.file_name(asset), sha=asset["blob"], type="blob", mode="100644", size=asset["bytes"])])
                return dict(sha=asset["blob"], size=asset["bytes"], encoding="base64",
                            content=p.base64.b64encode(b"X"*asset["bytes"]).decode())
        with self.assertRaisesRegex(ValueError, "GIT_BLOB_BYTES"):
            p.read_blob(TamperedBlob(), p.profile("APP01")[0], q["hold_tree"], asset)


class Fake:
    def __init__(self,q):
        self.q=q
        self.tag=None
        self.rel=None
        self.mutations=[]
        self.payload={}
        self.fail_upload=False

    def call(self,path,method="GET",data=None,missing=False,binary=False):
        repo=p.profile(self.q["project"])[0]
        prefix="repos/"+repo
        assert path.startswith(prefix)
        part=path[len(prefix):]
        if method!="GET":
            self.mutations.append((method,part))
        if part=="":
            return dict(id=p.profile(self.q["project"])[1],full_name=repo,private=True,
                        default_branch="main",permissions={"push":True})
        if part=="/git/ref/heads/main":
            return dict(object=dict(sha=self.q.get("integrated_source", self.q["source"])))
        if part.startswith("/git/commits/"):
            commit = part.rsplit("/", 1)[1]
            if commit == self.q["source"]:
                return dict(sha=commit,tree=dict(sha=self.q["tree"]))
            if commit == self.q.get("integrated_source", self.q["source"]):
                return dict(sha=commit,tree=dict(sha=self.q.get("integrated_tree", self.q["tree"])))
            raise AssertionError(commit)
        if part.startswith("/compare/"):
            return dict(status="ahead", ahead_by=1, behind_by=0,
                        merge_base_commit=dict(sha=self.q["source"]), too_large=False)
        if "/git/trees/" in part and "?recursive=1" in part:
            tree = part.split("/git/trees/", 1)[1].split("?", 1)[0]
            before = [
                dict(path="VERSION", sha="4"*40, type="blob", mode="100644", size=7),
                dict(path="src/VERSION.txt", sha="5"*40, type="blob", mode="100644", size=7),
                dict(path="docs/authority/CURRENT.md", sha="6"*40, type="blob", mode="100644", size=20),
                dict(path="src/app.php", sha="7"*40, type="blob", mode="100644", size=100),
            ]
            after = before + [dict(path=".github/workflows/vf-native-update.yml",
                sha="8"*40, type="blob", mode="100644", size=100)]
            entries = before if tree == self.q["tree"] else after
            return dict(sha=tree, truncated=False, tree=entries)
        if part.startswith("/git/ref/tags/"):
            return self.tag
        if part=="/git/refs" and method=="POST":
            self.tag=dict(object=dict(type="commit",sha=data["sha"]))
            return self.tag
        if part.startswith("/releases?"):
            return [copy.deepcopy(self.rel)] if self.rel else []
        if part=="/releases" and method=="POST":
            self.rel=dict(id=42,tag_name=data["tag_name"],target_commitish=data["target_commitish"],
                          body=data.get("body",""),draft=True,prerelease=False,assets=[])
            return copy.deepcopy(self.rel)
        if part=="/releases/42" and method=="PATCH":
            self.rel["draft"]=False
            return copy.deepcopy(self.rel)
        if part=="/releases/42" or part.startswith("/releases/tags/"):
            return copy.deepcopy(self.rel)
        if part.startswith("/releases/assets/"):
            return self.payload[int(part.rsplit("/",1)[1])]
        raise AssertionError(part)

    def upload(self,repo,rid,name,raw):
        self.mutations.append(("UPLOAD",name))
        if self.fail_upload:
            raise ValueError("UPLOAD_HTTP_403")
        aid=len(self.payload)+100
        self.payload[aid]=raw
        a=dict(id=aid,name=name,state="uploaded",size=len(raw),digest="sha256:"+p.sha(raw))
        self.rel["assets"].append(a)
        return a


class PublishTests(unittest.TestCase):
    def setup_stage(self,root,q):
        p.write_private(root/"verified.json",json.dumps(q).encode())
        for a in q["assets"]:
            p.write_private(root/p.file_name(a),DATA)

    def test_full_draft_tag_upload_publish_and_independent_readback(self):
        for project in ("APP101","APP07","DEV02"):
            q=req(project)
            with tempfile.TemporaryDirectory() as d:
                root=Path(d); self.setup_stage(root,q); api=Fake(q)
                p.publish(api,q,root)
                self.assertEqual(api.mutations[0],("POST","/releases"))
                self.assertEqual(api.mutations[-1],("PATCH","/releases/42"))
                n=len(api.mutations)
                p.readback(api,q,root)
                self.assertEqual(len(api.mutations),n)
                with self.assertRaisesRegex(ValueError,"TAG_RELEASE_EXISTS"):
                    p.publish(api,q,root)
                self.assertEqual(len(api.mutations),n)

    def test_dual_identity_publishes_original_source_not_integrated_main(self):
        q = req("APP01")
        q["integrated_source"] = "2"*40
        q["integrated_tree"] = "3"*40
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.setup_stage(root, q)
            api = Fake(q)
            p.publish(api, q, root)
            self.assertEqual(api.tag["object"]["sha"], q["source"])
            self.assertEqual(api.rel["target_commitish"], q["source"])
            self.assertIn("Integrated Main Source: " + q["integrated_source"], api.rel["body"])
            self.assertIn("Integrated Main Tree: " + q["integrated_tree"], api.rel["body"])

    def test_failed_upload_never_publishes_or_retries(self):
        q=req()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); self.setup_stage(root,q); api=Fake(q); api.fail_upload=True
            with self.assertRaisesRegex(ValueError,"UPLOAD_HTTP_403"):
                p.publish(api,q,root)
            self.assertTrue(api.rel["draft"])
            self.assertEqual(sum(x[0]=="UPLOAD" for x in api.mutations),1)
            self.assertFalse(any(x[0]=="PATCH" for x in api.mutations))
            self.assertFalse((root/"issued.json").exists())

    def test_mutated_local_or_remote_bytes_denied(self):
        q=req()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); self.setup_stage(root,q); api=Fake(q)
            name=p.file_name(q["assets"][0])
            (root/name).write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                p.publish(api,q,root)
            self.assertEqual(api.mutations,[])
            (root/name).write_bytes(DATA)
            p.publish(api,q,root)
            aid=next(iter(api.payload))
            api.payload[aid]=b"tampered"
            with self.assertRaisesRegex(ValueError,"ASSET_BYTES"):
                p.readback(api,q,root)

    def test_existing_draft_and_tag_are_not_replaced(self):
        q=req()
        for existing in ("tag","draft"):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);self.setup_stage(root,q);api=Fake(q)
                if existing=="tag":
                    api.tag=dict(object=dict(type="commit",sha=q["source"]))
                else:
                    api.rel=dict(id=42,tag_name="v"+q["version"],draft=True)
                with self.assertRaises(ValueError):
                    p.publish(api,q,root)
                self.assertEqual(api.mutations,[])

    def test_scope_and_metadata_deny(self):
        q=req(); a=q["assets"][0]
        for row in (dict(id=1,name=p.file_name(a),state="uploaded",size=a["bytes"],
                         digest="sha256:"+"0"*64),
                    dict(id=1,name="different",state="uploaded",size=a["bytes"],
                         digest="sha256:"+a["sha256"])):
            with self.assertRaises(ValueError):
                p.asset_receipt(row,p.file_name(a),a)
        api=Fake(q)
        with patch.object(api,"call",return_value=dict(id=1,private=True)):
            with self.assertRaisesRegex(ValueError,"PRIVATE_REPOSITORY_IDENTITY"):
                p.scope(api,q["project"],write=True)

    def test_proof_job_is_not_zero_steps_or_wrong_run(self):
        q=req()
        class Evidence:
            def __init__(self):
                self.steps=[{"name":"actual test","conclusion":"success"}]
            def call(self,path,**kw):
                if "/attempts/" in path:
                    return dict(total_count=1,jobs=[dict(id=2,run_id=1,conclusion="success",steps=self.steps)])
                return dict(id=1,repository={"id":p.RID},head_sha=H,run_attempt=1,status="completed",conclusion="success")
        api=Evidence()
        p.proof_refs(api,q,p.profile("APP101")[0])
        api.steps=[]
        with self.assertRaisesRegex(ValueError,"PROOF_JOB"):
            p.proof_refs(api,q,p.profile("APP101")[0])


if __name__ == "__main__":
    unittest.main()
