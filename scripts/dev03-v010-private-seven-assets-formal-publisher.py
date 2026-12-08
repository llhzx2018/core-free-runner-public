#!/usr/bin/env python3
"""DEV03 v0.1.0 one-use exact-source PRIVATE Release Publisher; no rebuilding."""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile

R="llhzx2018/dev-wordpress"
S="llhzx2018/system-runner-public"
OWNER="llhzx2018"
BRANCH="temporary/dev03-v010-7assets-formal-publisher"
BASE="verification(DEV03): v0.1.0 seven original assets NO PUBLISH"
GO="release(DEV03): v0.1.0 76e25afa HOLD-47073635 OWNER-FORMAL-GO"
TAG="v0.1.0"
SOURCE="76e25afae9dcd15f21bf8dd4c1f565f42a2cd9fc"
TREE="68feb69790989cefa264ccf399fb225b0dad7914"
HOLD="470736351fb3eda47faa51c4c1b58378783970fc"
HOLD_TREE="cebb37ad5e302d12564351ca2249b5de37a87a66"
BUNDLE=".retention/DEV03-v0.1.0-main-76e25afa-new-originals-visuals-NOT-ISSUED.zip"
BUNDLE_BYTES=909570
BUNDLE_SHA="6dfc1122d8c3ad73f8e0b96cd1fd1f5fa5a798221e0dc8f0441545395721ca13"
CONTROL={".github/workflows/dev03-v010-private-seven-assets-formal-publisher.yml","scripts/dev03-v010-private-seven-assets-formal-publisher.py"}
FILES={
    "vf-demo-theme-v0.1.0.zip":(18102,"1614dbe9597cab37179df149cae468da39b571939a47583961302cbabaa4828c"),
    "vf-demo-alpha-v0.1.0.zip":(22866,"69c528dd1e43e9916012ea76c65222ce6605873afa5e0dbd3d6189ee11f49a6d"),
    "vf-demo-beta-v0.1.0.zip":(7625,"5a765f701b9088c3e79b4f26e1f2e0fd534ba0bc2681c1d2ab558e51e5615c3b"),
    "vf-dev03-starters-v0.1.0.zip":(47210,"42cc0e452afff75e501a3eef512d96a6a4df7959472255a592a9e01ff1a86295"),
    "vf-dev03-modules-v0.1.0.zip":(35946,"0bbcbc7e1b639c201c88323608707e06c05cf0d85f654ac69c600aa2af7c6dae"),
}
MANIFESTS={"RELEASE_PROVENANCE.json","SHA256SUMS"}
ALL=set(FILES)|MANIFESTS
def need(condition,reason):
    if not condition: raise ValueError(reason)
def sha(data): return hashlib.sha256(data).hexdigest()
def command(*args,token=None,timeout=300):
    env=os.environ.copy()
    if token is not None: env["GH_TOKEN"]=token
    p=subprocess.run(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=timeout)
    need(p.returncode==0,"COMMAND_FAILED")
    return p.stdout.strip()
def git(repo,*args): return command("git","-C",str(repo),*args,timeout=40)
def api(path,token,absence=False):
    req=urllib.request.Request("https://api.github.com/repos/"+R+path,headers={
        "Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
        "X-GitHub-Api-Version":"2022-11-28"})
    try:
        with urllib.request.urlopen(req,timeout=35) as res: obj=json.load(res)
    except urllib.error.HTTPError as ex:
        if absence and ex.code==404: return None
        raise ValueError("GITHUB_HTTP_"+str(ex.code)) from None
    need(not absence,"TAG_OR_RELEASE_ALREADY_EXISTS")
    return obj
def event_gate(mode):
    e=json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    p=e.get("pull_request") or {}
    need(e.get("repository",{}).get("full_name")==S,"EVENT_REPOSITORY")
    need(e.get("sender",{}).get("login")==OWNER and p.get("user",{}).get("login")==OWNER,"OWNER")
    need(p.get("number")==4842 and p.get("state")=="open" and p.get("draft") is False,"PR_ID_AND_STATE")
    need(p.get("base",{}).get("ref")=="main" and p.get("base",{}).get("repo",{}).get("full_name")==S,"PR_BASE")
    need(p.get("head",{}).get("repo",{}).get("full_name")==S and p.get("head",{}).get("ref")==BRANCH,"PR_HEAD")
    required={"GITHUB_REPOSITORY":S,"GITHUB_ACTOR":OWNER,"GITHUB_TRIGGERING_ACTOR":OWNER,
              "GITHUB_EVENT_NAME":"pull_request","GITHUB_RUN_ATTEMPT":"1"}
    need(all(os.environ.get(k)==v for k,v in required.items()),"RUNTIME_OWNER_GATE")
    fresh=(e.get("action")=="edited" and p.get("title")==GO and
           e.get("changes",{}).get("title",{}).get("from")==BASE)
    if mode=="publish":
        need(fresh,"OWNER_GO_TITLE_TRANSITION")
        age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(p["updated_at"].replace("Z","+00:00"))).total_seconds()
        need(0<=age<=3600,"OWNER_GO_EVENT_STALE")
    else:
        need(fresh or (e.get("action") in ("opened","synchronize","reopened") and p.get("title")==BASE),"PREISSUE_EVENT")
    head=p["head"]["sha"]
    need(len(head)==40,"HEAD_SHA")
    need(git(".","rev-parse","HEAD")==head,"CURRENT_EXACT_WORKFLOW_COMMIT")
    diff=set(git(".","diff","--name-only","origin/main...HEAD").splitlines())
    need(diff==CONTROL,"ONLY_TWO_DEDICATED_PUBLISHER_FILES")
def verify_repo(read,write=None):
    r=api("",read)
    need(r.get("id")==1486357369 and r.get("private") is True and r.get("full_name")==R,"PRIVATE_REPOSITORY_ID")
    live=api("/git/ref/heads/main",read)
    need(live["object"]["sha"]==SOURCE,"FINAL_MAIN_SOURCE_MOVED")
    hold=api("/git/ref/heads/retention/dev03-v010-new-main-originals-20261208",read)
    need(hold["object"]["sha"]==HOLD,"HOLD_MOVED")
    if write is not None:
        w=api("",write)
        need(w.get("id")==1486357369 and w.get("private") is True and w.get("full_name")==R,"WRITER_TARGET_ID")
        need(w.get("permissions",{}).get("push") is True,"EXISTING_RELEASE_WRITER_NOT_AUTHORIZED")
        api("/git/ref/tags/"+TAG,write,True)
        api("/releases/tags/"+TAG,write,True)
def verify_zip(name,data):
    need(len(data)==FILES[name][0] and sha(data)==FILES[name][1],"FROZEN_ZIP_BYTES_"+name)
    with zipfile.ZipFile(__import__("io").BytesIO(data)) as z:
        need(z.testzip() is None and len(z.infolist())>0,"ZIP_BAD_"+name)
        names=z.namelist()
        need(len(names)==len(set(names)) and all(
            n and not n.startswith("/") and "\\" not in n and
            all(p not in ("",".","..") for p in n.split("/")) for n in names),"ZIP_PATH_"+name)
def verify_source_hold():
    main=Path("private-main")
    hold=Path("private-hold")
    need(git(main,"rev-parse","HEAD")==SOURCE and git(main,"rev-parse","HEAD^{tree}")==TREE,"MAIN_SOURCE_TREE")
    need((main/"VERSION").read_text().strip()=="0.1.0","VERSION")
    need(git(hold,"rev-parse","HEAD")==HOLD and git(hold,"rev-parse","HEAD^{tree}")==HOLD_TREE,"HOLD_ID")
    need(git(hold,"show","-s","--format=%P","HEAD")==SOURCE,"HOLD_SINGLE_PARENT")
    need(git(hold,"rev-parse","HEAD^^{tree}")!="","GIT_HISTORY") if False else None
    diff=git(hold,"diff","--name-only",SOURCE,HOLD).splitlines()
    need(diff==[BUNDLE],"HOLD_ONLY_ONE_BUNDLE")
    archive=hold/BUNDLE
    need(archive.is_file() and not archive.is_symlink(),"HOLD_FILE_MISSING")
    data=archive.read_bytes()
    need(len(data)==BUNDLE_BYTES and sha(data)==BUNDLE_SHA,"HOLD_RAW_BYTES_SHA")
    stage=Path(os.environ["RUNNER_TEMP"])/"dev03-formal-original-seven"
    stage.mkdir(mode=0o700)
    expected_original={"original/"+n for n in ALL}
    expected_visual={f"visual/{slug}-{width}.png" for slug in
        ("vf-demo-alpha","vf-demo-beta","vf-demo-theme","vf-demo-theme-updates")
        for width in (390,768,1440)}
    expected_visual.add("visual/vf-demo-theme-customizer-1440.png")
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        need(len(names)==len(set(names)) and set(names)==(expected_original|expected_visual|{"HANDOFF.json","VISUAL_RETAKE.json"}),"BUNDLE_22_PATHS")
        need(z.testzip() is None,"HOLD_ZIP_CORRUPT")
        rec=json.loads(z.read("HANDOFF.json"))
        need(rec.get("schema")=="vf.dev03.new-main-candidate-private-hold/1" and rec.get("status")=="NEW_CANDIDATE_NOT_ISSUED","HOLD_PROVENANCE")
        need(rec.get("source")==SOURCE and rec.get("tree")==TREE,"HOLD_SOURCE_TREE")
        need(rec.get("generation_run")==47973210488 and rec.get("supplemental_visual_run")==47974084115,"HOLD_RUN_PROVENANCE")
        entries={a["path"]:a for a in rec["files"]}
        need(set(entries)==expected_original|expected_visual,"HOLD_ENTRY_MANIFEST")
        for name in sorted(expected_original|expected_visual):
            raw=z.read(name);info=entries[name]
            need(len(raw)==info["bytes"] and sha(raw)==info["sha256"],"INNER_ORIGINAL_MISMATCH")
            if name in expected_original:
                out=stage/name.removeprefix("original/")
                out.write_bytes(raw)
            else:
                need(raw[:8]==b"\x89PNG\r\n\x1a\n" and len(raw)>1000,"VISUAL_EVIDENCE_INVALID")
    need({p.name for p in stage.iterdir()}==ALL,"SEVEN_ONLY")
    for n in FILES: verify_zip(n,(stage/n).read_bytes())
    manifest_raw=(stage/"RELEASE_PROVENANCE.json").read_bytes()
    m=json.loads(manifest_raw)
    need(m["schema"]=="vf.dev03.artifact-manifest/1" and m["version"]=="0.1.0","RELEASE_MANIFEST_SCHEMA")
    need(m["source_sha"]==SOURCE and m["tree_sha"]==TREE,"RELEASE_MANIFEST_ID")
    need({x["filename"] for x in m["assets"]}==set(FILES) and len(m["assets"])==5,"RELEASE_MANIFEST_FIVE")
    for item in m["assets"]:
        n=item["filename"];need(item["bytes"]==FILES[n][0] and item["sha256"]==FILES[n][1],"RELEASE_MANIFEST_ASSET")
    sums=(stage/"SHA256SUMS").read_text().splitlines()
    need(len(sums)==6,"SHA_SUMS_COUNT")
    for line in sums:
        parts=line.split("  ")
        need(len(parts)==2 and parts[1] in (set(FILES)|{"RELEASE_PROVENANCE.json"}),"SHA_SUMS_FORMAT")
        need(sha((stage/parts[1]).read_bytes())==parts[0],"SHA_SUMS_ENTRY")
    return stage
def publish(stage,write):
    # The independent exact Formal Release GO is bound to this precise Source/Tree/Hold.
    # Do not accept a pre-existing tag or release, do not overwrite assets.
    api("/git/ref/tags/"+TAG,write,True)
    api("/releases/tags/"+TAG,write,True)
    notes=("VF WordPress Engineering Assets v0.1.0 — private development-time optional library.\n"
           "Owner exact Formal Release GO 2026-12-08; Main Source "+SOURCE+"; Tree "+TREE+
           "; exact original hold "+HOLD+"; hold bundle SHA256 "+BUNDLE_SHA+".\n"
           "Five original ZIPs independently byte-identical to accepted WordPress candidate; "
           "reusable Starter and engineering modules. No Production, no APP101-103 adoption.\n"
           "Actual browser evidence and 13 screenshots remain privately retained in owning hold.\n")
    args=["gh","release","create",TAG,*[str(stage/n) for n in sorted(ALL)],"--repo",R,
          "--target",SOURCE,"--title","VF WordPress Engineering v0.1.0",
          "--notes",notes]
    command(*args,token=write,timeout=480)
    tag=api("/git/ref/tags/"+TAG,write)
    release=api("/releases/tags/"+TAG,write)
    need(tag["object"]["type"]=="commit" and tag["object"]["sha"]==SOURCE,"ISSUED_TAG_TARGET")
    need(release["tag_name"]==TAG and release["target_commitish"]==SOURCE and
         release["draft"] is False and release["prerelease"] is False,"ISSUED_RELEASE_IDENTITY")
    a=release["assets"]
    need(len(a)==7 and {x["name"] for x in a}==ALL,"ISSUED_ASSET_SET")
    remote=Path(os.environ["RUNNER_TEMP"])/"dev03-formal-remote-download"
    remote.mkdir(mode=0o700)
    command("gh","release","download",TAG,"--repo",R,"--dir",str(remote),token=write,timeout=480)
    need({p.name for p in remote.iterdir()}==ALL,"DOWNLOADED_ASSET_SET")
    for asset in sorted(a,key=lambda x:x["name"]):
        n=asset["name"]
        original=(stage/n).read_bytes()
        downloaded=(remote/n).read_bytes()
        size=len(original);digest=sha(original)
        need(asset.get("state")=="uploaded" and asset["size"]==size,"GITHUB_ASSET_METADATA_"+n)
        if asset.get("digest"):need(asset["digest"]=="sha256:"+digest,"GITHUB_ASSET_DIGEST_"+n)
        need(downloaded==original and sha(downloaded)==digest,"RELEASE_REMOTE_SHA_"+n)
        print("DEV03_RELEASE_ASSET_ID="+str(asset["id"])+" NAME="+n+" BYTES="+str(size)+" SHA256="+digest)
    need(api("",write).get("private") is True,"PRIVATE_RELEASE_VISIBILITY")
    print("DEV03_RELEASE_ID="+str(release["id"]))
    print("DEV03_V010_FORMAL_PRIVATE_TAG_SEVEN_ORIGINAL_REMOTE_BYTES=PASS")
def main():
    need(len(sys.argv)==2 and sys.argv[1] in ("probe","publish"),"MODE")
    mode=sys.argv[1]
    event_gate(mode)
    read=os.environ.get("VF_PRIVATE_READ_TOKEN","")
    need(len(read)>0,"PRIVATE_READ_CAPABILITY_MISSING")
    write=os.environ.get("VF_RELEASE_WRITE_TOKEN","") if mode=="publish" else None
    if mode=="publish":need(bool(write),"RELEASE_WRITE_CAPABILITY_MISSING")
    verify_repo(read,write)
    stage=verify_source_hold()
    print("DEV03_V010_FORMAL_SOURCE_TREE_HOLD_SEVEN_ASSET_SHA_AND_VISUALS=PASS")
    if mode=="publish": publish(stage,write)
    else: print("DEV03_PREISSUE_NO_TAG_RELEASE_WRITE=PASS")
if __name__=="__main__":
    try: main()
    except Exception as error:
        reason=str(error) if isinstance(error,ValueError) else "CONTROL_FAILURE"
        if not reason.isascii() or not all(c.isalnum() or c in "_-." for c in reason):reason="CONTROL_FAILURE"
        print("DEV03_FORMAL_DENIED:"+reason,file=sys.stderr)
        sys.exit(1)
