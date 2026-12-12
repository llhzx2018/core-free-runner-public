#!/usr/bin/env python3
"""Existing P01 workflow's read-only candidate lane. No release/write operation."""
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from scripts import shared_private_publisher as shared
from scripts import pages_runtime as pages

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts/p01-maintenance-release.py"
spec = importlib.util.spec_from_file_location("p01_maintenance", BUILDER)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
ISSUE = 5009
PREFIX = "VF-P01-SELF-UPGRADE-V1 "
PRODUCT = "llhzx2018/app-start"
CONTROL = "llhzx2018/system-runner-public"
CANDIDATE = ROOT / "p01-reviewed-candidate"
HEX = r"[0-9a-f]{40}"


def need(ok, code):
    if not ok:
        raise ValueError(code)


def stage():
    run = os.environ["GITHUB_RUN_ID"]
    need(re.fullmatch(r"[1-9][0-9]*", run), "RUN_ID")
    return Path(os.environ["RUNNER_TEMP"]) / ("p01-reviewed-" + run)


def clean_env():
    return {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "TMPDIR") if k in os.environ}


def command(args, *, cwd=ROOT, env=None, timeout=120):
    r = subprocess.run(args, cwd=cwd, env=clean_env() if env is None else env,
                       capture_output=True, timeout=timeout)
    need(r.returncode == 0, "COMMAND_FAILED")
    return r.stdout


def local_git(root, *args):
    return command(["git", "-C", str(root), *args]).decode().strip()


def candidate_witness():
    # Temporary adoption-only fixture. Never treats this same-version source
    # as a releasable product or a future permanent channel.
    return dict(candidate_pr=1984, remote="legacy", review={
        "schema": "p01-reviewed-updater-self-upgrade/v1",
        "source_version": "2.47.518", "version": "2.47.518",
        "source": "47fb49d6a5ee56126d1b371eb282c1c1274edc41",
        "source_tree": "a680d54940c79c43cda6bd374f89cfe0de0b2b94",
        "target_sha": "bf425ab57115fd4583565c56e26f19ed7b58ea56",
        "target_tree": "fcec5c47a615a4ea0e20261e20dc1d5950e6f6c4",
        "release_id": 471118150,
        "full": {"id":840603818,"bytes":1877913,"sha256":"31465c42b06899304229a33438d644b6386874d9c6d28034148a0899b3dcd0b6"},
        "update":{"id":840603822,"bytes":4067215,"sha256":"e704f767b855a0d5fd21516cc36329aa9b5eff4870c45f71b82930a43c4bbe14"},
        "changes":{
            "app/CoreUpdates/GitHubClient.php":"13c8f43f545561c9f7943d03da89d6e86caa200b",
            "app/CoreUpdates/PermanentGitHubClient.php":"b7f4450dfd00eeb519b9691fd77a400e5fa3524d",
            "app/CoreUpdates/PermanentGitHubTransport.php":"cb5664e51e8a6cdadcf9803572b98b086556de2f",
            "app/CoreUpdates/RepositoryIdentity.php":"07a30f845a70a53c1b1e9b19827f925392b6c542",
            "app/CoreUpdates/UpdateAdapter.php":"94b97a018d4266bf568e3963c8cc412b1d37d1ac",
            "app/CoreUpdates/UpdateCore.php":"0225bc8ca6b0869c49f859641e3265eb1d553cd7",
            "app/PermanentUpdateMethods.php":"f1e63f05b9d035140d725b70d5d570ea93bab7c0",
            "app/UpdateManager.php":"5dbf57502af0ee4fc49c46e186921aea25b32090"
        }})


def admit():
    e=shared.load(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    need(e.get("repository",{}).get("id")==shared.RID and
         e.get("repository",{}).get("full_name")==CONTROL and
         shared.owner(e.get("sender",{})) and
         os.environ.get("GITHUB_ACTOR_ID")==str(shared.OID) and
         os.environ.get("GITHUB_TRIGGERING_ACTOR")==shared.OWNER and
         os.environ.get("GITHUB_RUN_ATTEMPT")=="1", "OWNER_RUNTIME")
    kind=os.environ["GITHUB_EVENT_NAME"]
    if kind=="pull_request":
        pr=e["pull_request"]
        need(shared.owner(pr.get("user",{})) and pr["head"]["repo"]["id"]==shared.RID and
             pr["head"]["ref"]=="fix/p01-reviewed-updater-builder" and
             pr["base"]["ref"]=="main" and local_git(ROOT,"rev-parse","HEAD")==pr["head"]["sha"],
             "ADOPTION_FIXTURE")
        request=candidate_witness()
        fixture=True
    else:
        need(kind=="issue_comment" and e.get("action")=="created" and
             e["issue"]["number"]==ISSUE and not e["issue"].get("pull_request") and
             os.environ.get("GITHUB_REF")=="refs/heads/main" and
             os.environ.get("GITHUB_WORKFLOW_REF")==CONTROL+"/.github/workflows/p01-maintenance-release.yml@refs/heads/main",
             "TRUSTED_MAIN_EVENT")
        c=e["comment"]
        shared.fresh(c)
        need(c["body"].startswith(PREFIX) and len(c["body"])<=20000,"REQUEST")
        request=shared.load(c["body"][len(PREFIX):])
        need(isinstance(request,dict) and set(request)=={"control","candidate_pr","remote","review"} and
             request["control"]==os.environ.get("GITHUB_SHA")==os.environ.get("GITHUB_WORKFLOW_SHA"),
             "EXACT_CONTROL_REQUEST")
        api=shared.ReadOnly()
        pages.require_branch(shared.get(api,CONTROL,"/branches/main"),request["control"])
        need(local_git(ROOT,"rev-parse","HEAD")==request["control"],"CONTROL_CHECKOUT")
        live=shared.get(api,CONTROL,"/issues/comments/"+str(c["id"]))
        shared.fresh(live)
        need(all(live.get(k)==c.get(k) for k in ("id","body","created_at","updated_at","issue_url")) and
             live.get("issue_url")=="https://api.github.com/repos/"+CONTROL+"/issues/"+str(ISSUE),
             "LIVE_OWNER_REQUEST")
        runs=shared.get(api,CONTROL,"/actions/workflows/pages-security-gate.yml/runs?head_sha="+request["control"]+"&event=push&per_page=100")
        valid=[r for r in runs.get("workflow_runs",[]) if r.get("head_sha")==request["control"] and
               r.get("head_branch")=="main" and r.get("event")=="push" and r.get("conclusion")=="success" and r.get("run_attempt")==1]
        need(len(valid)==1,"MAIN_SECURITY_REQUIRED")
        jobs=shared.get(api,CONTROL,"/actions/runs/"+str(valid[0]["id"])+"/jobs?per_page=100")
        need(any(j.get("name")==pages.SECURITY_CHECK and j.get("conclusion")=="success" and j.get("steps")
                 for j in jobs.get("jobs",[])), "MAIN_SECURITY_JOB")
        fixture=False
    need(type(request.get("candidate_pr")) is int and request["candidate_pr"]>0 and
         request.get("remote") in ("legacy","permanent"),"REQUEST_SCOPE")
    root=stage()
    root.mkdir(mode=0o700,exist_ok=False)
    shared.write_private(root/"review.json",json.dumps(request["review"]).encode())
    q=build.reviewed_inputs(root/"review.json")
    request["fixture"]=fixture
    shared.write_private(root/"request.json",json.dumps(request).encode())
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
        f.write("source="+q["target_sha"]+"\n")
    print("P01_REVIEWED_REQUEST=PASS")


def read_inputs():
    root=stage()
    req=shared.load((root/"request.json").read_bytes())
    q=build.reviewed_inputs(root/"review.json")
    api=shared.ReadOnly()
    repo=shared.scope(api,"APP01")
    pr=shared.get(api,repo,"/pulls/"+str(req["candidate_pr"]))
    need(pr["base"]["repo"]["id"]==1332761748 and pr["head"]["repo"]["id"]==1332761748 and
         pr["base"]["ref"]=="main" and shared.owner(pr.get("user",{})) and
         ((pr.get("state")=="open" and pr["head"]["sha"]==q["target_sha"]) or
          (pr.get("merged") is True and pr.get("merge_commit_sha")==q["target_sha"])),
         "OWNING_EXACT_PR")
    shared.commit_tree(api,repo,q["target_sha"],q["target_tree"])
    # The read-only capability actually has to access both registered
    # repositories. Never use the Publisher write token to obtain inputs.
    ch=shared.get(api,"llhzx2018/system-updates")
    need(ch.get("id")==1334867234 and ch.get("private") is True and ch.get("default_branch")=="main","SYS02_READ_SCOPE")
    print("P01_SYS02_REGISTERED_READ_SCOPE=PASS")
    build.download_reviewed_predecessor(q,root/"originals")


def run_build(q, candidate, out, inspect=False):
    root=stage()
    review=root/("inspect-review.json" if inspect else "build-review.json")
    shared.write_private(review,json.dumps(q).encode())
    originals=root/"originals"
    src=q["source_version"]
    cmd=[sys.executable,str(BUILDER),"--candidate",str(candidate/"src"),
         "--baseline-full",str(originals/("VF-Start-V"+src+"-FULL.zip")),
         "--baseline-repair",str(originals/("VF_Start_V"+src+"_UPDATE.zip")),
         "--out",str(out),"--version",q["version"],"--source-version",src,
         "--target-sha",q["target_sha"],"--target-tree",q["target_tree"],
         "--updater-review",str(review)]
    if inspect:
        cmd.append("--inspect-only")
    result=subprocess.run(cmd,capture_output=True,env=clean_env(),timeout=180)
    if result.returncode:
        # Print only known builder guard codes; never product source or raw output.
        err=result.stderr.decode(errors="replace").strip().splitlines()
        last=err[-1] if err else ""
        if re.fullmatch(r"[a-zA-Z0-9 /_-]{1,120}",last) and any(last.startswith(x) for x in
                ("reviewed ","historical ","baseline ","candidate ","unsafe ","self-upgrade ","protected ","maintenance ")):
            print("P01_BUILDER_STOP="+last,flush=True)
        raise ValueError("P01_REVIEWED_BUILDER_FAILED")
    need(b"P01_REVIEWED_UPDATER_INPUTS=PASS;MACHINE_ACCEPTANCE=NOT_RUN" in result.stdout,"BUILDER_RECEIPT")
    print("P01_REVIEWED_UPDATER_INPUTS=PASS;MACHINE_ACCEPTANCE=NOT_RUN",flush=True)


def prove():
    root=stage()
    req=shared.load((root/"request.json").read_bytes())
    q=build.reviewed_inputs(root/"review.json")
    need(local_git(CANDIDATE,"rev-parse","HEAD")==q["target_sha"] and
         local_git(CANDIDATE,"rev-parse","HEAD^{tree}")==q["target_tree"],"EXACT_CANDIDATE")
    run_build(q,CANDIDATE,root/"never-created",inspect=True)
    need(not (root/"never-created").exists(),"INSPECT_WRITES")
    if q["version"]==q["source_version"]:
        if not req["fixture"]:
            print("P01_BUILD_DEFERRED=VERSION_NOT_ADVANCED")
            return
        # Disposable local fixture only: never push, preserve the exact
        # reviewed eight updater blobs, change solely version identity.
        fixture=root/"fixture"
        command(["git","-C",str(CANDIDATE),"worktree","add","--detach",str(fixture),q["target_sha"]])
        version="9999.0.1"
        (fixture/"VERSION").write_text(version+"\n")
        (fixture/"src/VERSION.txt").write_text(version+"\n")
        boot=fixture/"src/app/bootstrap.php"
        original=boot.read_bytes()
        old=("define('VF_VERSION', '"+q["source_version"]+"');").encode()
        new=("define('VF_VERSION', '"+version+"');").encode()
        need(original.count(old)==1,"FIXTURE_VERSION_ANCHOR")
        boot.write_bytes(original.replace(old,new,1))
        command(["git","-C",str(fixture),"add","VERSION","src/VERSION.txt","src/app/bootstrap.php"])
        command(["git","-C",str(fixture),"-c","user.name=VF isolated fixture","-c",
                 "user.email=fixture@example.invalid","-c","commit.gpgsign=false","commit","-m","TEST ONLY version identity"])
        q=dict(q,version=version,target_sha=local_git(fixture,"rev-parse","HEAD"),
               target_tree=local_git(fixture,"rev-parse","HEAD^{tree}"))
        target=fixture
        print("P01_DISPOSABLE_VERSION_FIXTURE=YES;PRODUCT_RELEASE_ELIGIBLE=NO",flush=True)
    else:
        target=CANDIDATE
    out=root/"built"
    run_build(q,target,out)
    env=clean_env()
    env.update(ART=str(out),REL=str(root/"originals"),VERSION=q["version"],SOURCE=q["source_version"],
               MODE="reviewed-updater-self-upgrade",TARGET_SHA=q["target_sha"])
    result=subprocess.run(["bash",str(ROOT/"scripts/p01-maintenance-artifact-gate.sh")],
                          env=env,cwd=ROOT,capture_output=True,timeout=600)
    output=result.stdout.decode(errors="replace").splitlines()+result.stderr.decode(errors="replace").splitlines()
    markers={l for l in output if re.fullmatch(r"P01_[A-Z0-9_]+=PASS",l)}
    for line in sorted(markers):
        print(line,flush=True)
    for line in output:
        if re.fullmatch(r"P01_GATE_FAIL_LINE=[0-9]+",line):
            print(line,flush=True)
    required={"P01_CLEAN_FULL_INSTALL=PASS","P01_ATOMIC_UPGRADE_AND_IDEMPOTENCY=PASS",
              "P01_ATOMIC_ROLLBACK=PASS","P01_SELF_UPGRADE_AUTH_AND_PRIVATE_DATA=PASS",
              "P01_SELF_UPGRADE_RECOVERY_POINT=PASS","P01_SELF_UPGRADE_INTERRUPTED_RECOVERY=PASS"}
    need(result.returncode==0 and required<=markers,"P01_REAL_ATOMIC_GATE")
    need(local_git(CANDIDATE,"rev-parse","HEAD")==req["review"]["target_sha"] and
         not local_git(CANDIDATE,"status","--porcelain"),"PRODUCT_SOURCE_CHANGED")
    print("P01_SELF_UPGRADE_TRANSACTION_PROOF=PASS;FIXTURE="+("YES" if req["fixture"] else "NO"))


def remote():
    root=stage()
    req=shared.load((root/"request.json").read_bytes())
    q=build.reviewed_inputs(root/"review.json")
    need(local_git(CANDIDATE,"rev-parse","HEAD")==q["target_sha"] and
         local_git(CANDIDATE,"rev-parse","HEAD^{tree}")==q["target_tree"] and
         not local_git(CANDIDATE,"status","--porcelain"),"REMOTE_EXACT_SOURCE")
    env=clean_env()
    env["VF_PRIVATE_READ_TOKEN"]=os.environ["GH_TOKEN"]
    env["VF_TEST_STAGE"]=str(root)
    env["VF_TEST_MODE"]=req["remote"]
    # Same fixed owning native remote probe; do not substitute a fabricated
    # permanent offer or switch transport after a refused operation.
    program=r'''require "src/app/CoreUpdates/PermanentGitHubClient.php";
require "src/app/CoreUpdates/UpdateCore.php";
try {
$t=getenv("VF_PRIVATE_READ_TOKEN"); $stage=getenv("VF_TEST_STAGE");
$legacy=getenv("VF_TEST_MODE")==="legacy";
$ch=1334867234; $prod=1332761748;
$client=$legacy ? new CoreUpdates\PermanentGitHubClient($t) : CoreUpdates\PermanentGitHubClient::forPermanent($t,$ch,$prod);
$m=$legacy ? $client->fetchProjectManifest("llhzx2018/system-updates","P01.json","main",$ch,null,true) : $client->fetchProjectManifest("llhzx2018/system-updates","P01-PERMANENT.json","main");
if(($m["project_id"]??null)!=="P01"||($m["component_id"]??null)!=="APP"||($m["update_type"]??null)!=="ATOMIC"||($m["backup_required"]??null)!==true||($m["rollback_supported"]??null)!==true)exit(9);
$core=$legacy ? new CoreUpdates\UpdateCore("P01","APP") : new CoreUpdates\UpdateCore("P01","APP",$prod,$ch);
$core->validateManifest($m);
if($m["asset_bytes"]>67108864||basename($m["asset_name"])!==$m["asset_name"])exit(10);
$path=$stage."/".$m["asset_name"];
$client->downloadManifestAsset($m,$prod,"llhzx2018/app-start",$path,true,"main",$legacy?null:$ch,$legacy);
if(($core->verifyPackage($path,$m)["status"]??null)!=="VERIFIED")exit(11);
if(!$legacy)$client->assertVerifiedDownload($m,$path,$ch,$prod);
if(!unlink($path))exit(12);
echo $legacy?"P01_LEGACY_CHANNEL_REMOTE_BYTES=PASS\n":"P01_PERMANENT_CHANNEL_SAME_CLIENT_REMOTE_BYTES=PASS\n";
} catch (Throwable $e) {
$msg=$e->getMessage();
echo "P01_REMOTE_CLIENT_STOP=".(preg_match('/^[A-Z][A-Z0-9_]{2,95}$/D',$msg)?$msg:(preg_match('/\bHTTP[ =:]*(401|403|404|429|5[0-9]{2})\b/i',$msg,$a)?("HTTP_".$a[1]):"UNCLASSIFIED"))."\n";
exit(1);
}'''
    result=subprocess.run(["php","-r",program],cwd=CANDIDATE,env=env,capture_output=True,timeout=300)
    expected=b"P01_LEGACY_CHANNEL_REMOTE_BYTES=PASS" if req["remote"]=="legacy" else b"P01_PERMANENT_CHANNEL_SAME_CLIENT_REMOTE_BYTES=PASS"
    if result.returncode or result.stdout.strip()!=expected:
        for line in result.stdout.decode(errors="replace").splitlines():
            if re.fullmatch(r"P01_REMOTE_CLIENT_STOP=[A-Z0-9_]{1,96}",line): print(line,flush=True)
        raise ValueError("P01_ACTUAL_REMOTE_CLIENT_FAILED")
    print(expected.decode(),flush=True)


if __name__=="__main__":
    os.umask(0o077)
    try:
        {"admit":admit,"read-inputs":read_inputs,"prove":prove,"remote":remote}[sys.argv[1]]()
    except (Exception,SystemExit) as exc:
        code=str(exc)
        print("P01_REVIEWED_STOP="+(code if re.fullmatch(r"[A-Z0-9_]{1,100}",code) else "CONTROL_FAILURE"))
        raise SystemExit(1)
