"""One-use exact APP101 v1.35.230 Private publication; isolated existing Publisher pattern."""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

REPO = "llhzx2018/app-wp-theme"
BASE = "repos/" + REPO
PUBLIC = "repos/llhzx2018/system-runner-public"
RID = 1332775599
SOURCE = "fb8dd447437bdb6435fb30b9586549a7957eba83"
TREE = "35d1d4ad0c85d18fcc181f8fa44aab3528ba6207"
HOLD = "69d1df2a46da415ab4797eb63d9c099b21510b6c"
HOLD_TREE = "5ab5d9dc3cdbf2646a082fdec4782fb8fac593e4"
VERSION = "1.35.230"
TAG = "v" + VERSION
BUNDLE = "private-hold"
SIZE = 2053226
DIGEST = "ec0342eae2be21f6383ecfc88d36186dc3695f048f48869412905f924e58d1b7"
BLOB = "37626b880eef313219c89be55feca5c6c61bd01d"
PACKAGE = "vf-tools-theme_V1.35.230.zip"
PACKAGE_SIZE = 2053226
PACKAGE_SHA = "ec0342eae2be21f6383ecfc88d36186dc3695f048f48869412905f924e58d1b7"
NAMES = {PACKAGE, "RELEASE_PROVENANCE.json", "SHA256SUMS"}
FILES = {}
PRIVATE = pathlib.Path(".private-app101-hold").resolve()
TMP = pathlib.Path(os.environ["RUNNER_TEMP"]) / ("app101-v135230-publisher-" + os.environ["GITHUB_RUN_ID"])
CONTROL = {".github/workflows/app101-v135230-exact-private-publisher.yml", "scripts/temporary_app101_v135230_exact_publisher.py", "scripts/app101-v135230-exact-publisher-spec.json"}

def need(ok, code):
    if not ok:
        raise ValueError(code)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def command(args, data=None, timeout=120):
    p = subprocess.run(args, input=data, capture_output=True, timeout=timeout)
    need(p.returncode == 0, "COMMAND_FAILED_" + str(p.returncode))
    return p.stdout

def api(path, method="GET", data=None, missing=False):
    p = subprocess.run(["gh", "api", path, "-X", method] +
                       (["--input", "-"] if data is not None else []),
                       input=json.dumps(data).encode() if data is not None else None,
                       capture_output=True, timeout=120)
    if p.returncode:
        if missing and b"HTTP 404" in p.stderr:
            return None
        m = re.search(rb"HTTP ([0-9]{3})", p.stderr)
        raise ValueError("API_HTTP_" + (m[1].decode() if m else "UNKNOWN"))
    return json.loads(p.stdout)

def gt(*args):
    return command(["git", "-C", str(PRIVATE), *args]).decode().strip()

def event_gate():
    e = json.loads(pathlib.Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    p = e["pull_request"]
    need(e["action"] == "opened" and e["repository"]["id"] == 1334918847 and
         e["repository"]["full_name"] == "llhzx2018/system-runner-public" and
         e["sender"]["id"] == 211045687 and p["user"]["id"] == 211045687 and
         p["head"]["repo"]["id"] == 1334918847 and p["head"]["repo"]["full_name"] == "llhzx2018/system-runner-public" and
         p["head"]["ref"] == "temporary/app101-v135230-exact-publisher-20261211" and
         p["base"]["ref"] == "main" and p["state"] == "open" and p["draft"] is False and
         p["title"] == "release(APP101): v1.35.230 fb8dd447 HOLD-69d1df2a OWNER-FORMAL-GO" and
         os.environ["GITHUB_ACTOR"] == "llhzx2018" and os.environ["GITHUB_TRIGGERING_ACTOR"] == "llhzx2018" and
         os.environ["GITHUB_RUN_ATTEMPT"] == "1", "EXACT_OWNER_GO_EVENT")
    need(command(["git", "rev-parse", "HEAD"]).decode().strip() == p["head"]["sha"], "EXACT_CONTROL_SHA")
    need(set(command(["git","diff","--name-only","origin/main...HEAD"]).decode().splitlines()) == CONTROL, "EXACT_CONTROL_DIFF")

def scope():
    r = api(BASE)
    need(r.get("id") == RID and r.get("full_name") == REPO and r.get("private") is True and
         r.get("default_branch") == "main", "PRIVATE_REPOSITORY_IDENTITY")
    return r

def read_admission():
    scope()
    pr = api(BASE + "/pulls/394")
    need(pr.get("merged") is True and pr.get("merge_commit_sha") == SOURCE and
         pr["base"]["repo"]["id"] == RID and pr["base"]["ref"] == "main", "MERGED_SOURCE")
    need(api(BASE+"/git/commits/"+SOURCE)["tree"]["sha"] == TREE and
         api(BASE+"/git/ref/heads/main")["object"]["sha"] == SOURCE, "MAIN_SOURCE_TREE")
    need(api(BASE+"/git/ref/heads/hold/app101-v135230-formal-20261211")["object"]["sha"] == HOLD, "HOLD_REF")
    run = api(PUBLIC + "/actions/runs/48757217350")
    jobs = api(PUBLIC + "/actions/runs/48757217350/jobs")["jobs"]
    need(run.get("conclusion") == "success" and any(j.get("id") == 149887626871 and
         j.get("conclusion") == "success" and j.get("steps") for j in jobs), "ORIGINAL_ADMISSION_RUN")

def absent():
    need(api(BASE + "/git/ref/tags/" + TAG, missing=True) is None and
         api(BASE + "/releases/tags/" + TAG, missing=True) is None and
         all(r.get("tag_name") != TAG for r in api(BASE + "/releases?per_page=100")), "TAG_OR_RELEASE_EXISTS")

def exact_original():
    need(gt("rev-parse","HEAD") == HOLD and gt("rev-parse","HEAD^{tree}") == HOLD_TREE and
         gt("show","-s","--format=%P","HEAD") == SOURCE and gt("rev-parse",SOURCE+"^{tree}") == TREE and
         gt("show",SOURCE+":VERSION") == VERSION, "HOLD_SOURCE_TREE")
    folder=PRIVATE/BUNDLE
    blobs={PACKAGE:BLOB,"RELEASE_PROVENANCE.json":"de25a487c0c855f0e92959fce3d0d39c949c2b9c","SHA256SUMS":"d64bae1a7c62b36dc6a191329d1aa31e33deb237","native-pass.log":"53e103e31ee422f4ad64db9426d772e03b430e4e","package-preflight.json":"8005e0333ea59699c43cc09a61594fd9e1fd9e45","receipt.json":"0728819863df65e7e3dbcb6e173b5ea7d8f9a39a"}
    need(set(gt("diff","--name-only",SOURCE,HOLD).splitlines())=={BUNDLE+"/"+n for n in blobs} and set(x.name for x in folder.iterdir())==set(blobs),"HOLD_INVENTORY")
    result={}
    for n,expected in blobs.items():
        p=folder/n
        need(p.is_file() and not p.is_symlink(),"ORIGINAL_PATH")
        b=p.read_bytes()
        need(hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==expected and gt("rev-parse",HOLD+":"+BUNDLE+"/"+n)==expected,"ORIGINAL_BLOB")
        if n in NAMES: result[n]=b
    need(len(result[PACKAGE])==PACKAGE_SIZE and sha(result[PACKAGE])==PACKAGE_SHA,"ORIGINAL_PACKAGE")
    m=json.loads(result["RELEASE_PROVENANCE.json"])
    need(m["source"]==SOURCE and m["tree"]==TREE and m["version"]==VERSION and m["repository_id"]==RID and m["asset_bytes"]==PACKAGE_SIZE and m["asset_sha256"]==PACKAGE_SHA and m["zip_files"]==485 and m["issued"] is False,"RELEASE_PROVENANCE")
    need(result["SHA256SUMS"].decode().strip()==PACKAGE_SHA+"  "+PACKAGE,"SHA256SUMS")
    FILES.clear()
    FILES.update({n:(len(v),sha(v)) for n,v in result.items()})
    return result

def marker():
    return {"run":os.environ["GITHUB_RUN_ID"],"source":SOURCE,"tree":TREE,"hold":HOLD,"bytes":SIZE,"sha256":DIGEST}

def stage():
    event_gate()
    data=exact_original()
    read_admission()
    absent()
    TMP.mkdir(mode=0o700,exist_ok=False)
    for n,b in data.items():
        (TMP/n).write_bytes(b)
    (TMP/"admitted.json").write_text(json.dumps(marker()))
    print("APP101_V135230_EXACT_ORIGINAL_READ_ADMISSION=PASS")

def staged():
    need(json.loads((TMP/"admitted.json").read_bytes())==marker(),"ADMISSION_MARKER")
    data=exact_original()
    for n,b in data.items():
        p=TMP/n
        need(p.is_file() and not p.is_symlink() and p.read_bytes()==b,"STAGED_ORIGINAL_"+n)
    return data

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def upload(release_id,n,b):
    url="https://uploads.github.com/repos/"+REPO+"/releases/"+str(release_id)+"/assets?name="+urllib.parse.quote(n,safe="")
    req=urllib.request.Request(url,data=b,method="POST",headers={
        "Authorization":"Bearer "+os.environ["GH_TOKEN"],"Accept":"application/vnd.github+json",
        "Content-Type":"application/octet-stream","X-GitHub-Api-Version":"2022-11-28"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=180) as response:
            a=json.load(response)
    except urllib.error.HTTPError as e:
        raise ValueError("UPLOAD_HTTP_"+str(e.code)) from None
    need(a["name"]==n and a["state"]=="uploaded" and a["size"]==FILES[n][0] and
         a["digest"]=="sha256:"+FILES[n][1] and isinstance(a["id"],int),"UPLOAD_RECEIPT")
    print("APP101_V135230_UPLOADED_ASSET_ID="+str(a["id"])+";NAME="+n)
    return a["id"]

def check_assets(rel,ids):
    a=rel["assets"]
    need(len(a)==len(NAMES) and {x["name"] for x in a}==NAMES and len({x["id"] for x in a})==len(NAMES),"ASSET_SET")
    for x in a:
        n=x["name"]
        need(x["id"]==ids[n] and x["size"]==FILES[n][0] and x["digest"]=="sha256:"+FILES[n][1] and
             x["state"]=="uploaded","ASSET_METADATA_"+n)

def issue():
    event_gate()
    data=staged()
    r=scope()
    need(r.get("permissions",{}).get("push") is True,"EXISTING_PUBLISHER_SCOPE")
    need(api(BASE+"/git/ref/heads/main")["object"]["sha"]==SOURCE,"MAIN_CHANGED")
    absent()
    notes=("VF Tools Theme v1.35.230 — permanent Repository ID update identity.\n\n"
           "Repository ID: "+str(RID)+"\nSource: "+SOURCE+"\nTree: "+TREE+"\nPrivate Hold: "+HOLD+
           "\nOriginal package: "+PACKAGE+"\nBytes: "+str(PACKAGE_SIZE)+"\nSHA256: "+PACKAGE_SHA+
           "\n\nNative WordPress install, transition from official 1.35.229, permanent identity successor upgrade, corrupt-package refusal, post-install failure recovery and state preservation were verified on the exact source and original bytes. Official channel admission and Owner manual online apply remain separate. Original provenance and checksum files are retained byte-for-byte; issued=false records the pre-issuance build state. No Production or Migration.")
    rel=api(BASE+"/releases","POST",{"tag_name":TAG,"target_commitish":SOURCE,
         "name":"VF Tools Theme v1.35.230","body":notes,"draft":True,"prerelease":False,"make_latest":"true"})
    need(rel["draft"] is True and rel["tag_name"]==TAG and rel["target_commitish"]==SOURCE,"DRAFT_IDENTITY")
    print("APP101_V135230_DRAFT_ID="+str(rel["id"]))
    tag=api(BASE+"/git/ref/tags/"+TAG,missing=True)
    if tag is None:
        tag=api(BASE+"/git/refs","POST",{"ref":"refs/tags/"+TAG,"sha":SOURCE})
    need(tag["object"]["sha"]==SOURCE and tag["object"]["type"]=="commit","TAG_EXACT")
    ids={n:upload(rel["id"],n,data[n]) for n in sorted(FILES)}
    draft=api(BASE+"/releases/"+str(rel["id"]))
    need(draft["draft"] is True and draft["target_commitish"]==SOURCE,"DRAFT_ASSETS")
    check_assets(draft,ids)
    final=api(BASE+"/releases/"+str(rel["id"]),"PATCH",{"draft":False,"make_latest":"true","target_commitish":SOURCE})
    need(final["draft"] is False and final["prerelease"] is False and final["target_commitish"]==SOURCE and final["tag_name"]==TAG,"PUBLISHED_IDENTITY")
    check_assets(final,ids)
    (TMP/"issued.json").write_text(json.dumps({"id":final["id"],"assets":ids}))
    print("APP101_V135230_RELEASE_CREATED="+str(final["id"]))

def readback():
    event_gate()
    data=staged()
    read_admission()
    receipt=json.loads((TMP/"issued.json").read_bytes())
    tag=api(BASE+"/git/ref/tags/"+TAG)
    rel=api(BASE+"/releases/tags/"+TAG)
    need(tag["object"]["sha"]==SOURCE and tag["object"]["type"]=="commit" and
         api(BASE+"/git/commits/"+SOURCE)["tree"]["sha"]==TREE and rel["id"]==receipt["id"] and
         rel["tag_name"]==TAG and rel["target_commitish"]==SOURCE and rel["draft"] is False and
         rel["prerelease"] is False,"REMOTE_RELEASE_IDENTITY")
    check_assets(rel,receipt["assets"])
    for a in sorted(rel["assets"],key=lambda a:a["name"]):
        n=a["name"]
        b=command(["gh","api",BASE+"/releases/assets/"+str(a["id"]),"-H","Accept: application/octet-stream"],timeout=180)
        need(b==data[n] and len(b)==FILES[n][0] and sha(b)==FILES[n][1],"REMOTE_ORIGINAL_BYTES_"+n)
        print("APP101_V135230_REMOTE_ASSET=PASS;RELEASE="+str(rel["id"])+";ASSET="+str(a["id"])+";NAME="+n+";BYTES="+str(len(b))+";SHA256="+sha(b))
    print("APP101_V135230_FORMAL_PRIVATE_TAG_THREE_ORIGINAL_REMOTE_BYTES=PASS")

if __name__=="__main__":
    try:
        {"verify":stage,"issue":issue,"readback":readback}[sys.argv[1]]()
    except Exception as e:
        reason=str(e) if isinstance(e,ValueError) else type(e).__name__
        print("APP101_V135230_STOP="+(reason if re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",reason) else "CONTROL_FAILURE"))
        sys.exit(1)
