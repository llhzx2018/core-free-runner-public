"""One-use exact DEV03 v0.1.1 Private publication; isolated existing Publisher pattern."""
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

REPO = "llhzx2018/dev-wordpress"
BASE = "repos/" + REPO
PUBLIC = "repos/llhzx2018/system-runner-public"
RID = 1486357369
SOURCE = "fd7825ce577b00832c22bc391679a7d9bafa2774"
TREE = "d29dc4bb1f3213ee8028b85b793b1dd52ce8cd96"
HOLD = "de113cc48f9142198e39b4cd068392b98b139cfc"
HOLD_TREE = "d210fbccaa056baa88fdb10b016bfa2739d555d1"
VERSION = "0.1.1"
TAG = "v" + VERSION
BUNDLE = ".retention/DEV03-v0.1.1-main-fd7825ce-originals-NOT-ISSUED.zip"
SIZE = 167677
DIGEST = "35f1d2885aa6636260ef4c1bcd5c99c6dea2fedfddf0dc9533308d8352efc8e7"
BLOB = "9da8121c63a0aea836a026289feb2d1e448a3b8b"
FILES = {
    "vf-demo-alpha-v0.1.1.zip": (33172, "187a2693ed31bee32b4c60a5a98fae0148759a9f8dd69cfe40861f187f02dd02"),
    "vf-demo-beta-v0.1.1.zip": (7625, "8496f6420c34f2acf399b8661616fa235b5f6098fe984dac72719c3eb136a980"),
    "vf-demo-theme-v0.1.1.zip": (28399, "48625d9a2f3584eb111161a59b877f86e8b5aca4d0bde3b499b4c3be936421d3"),
    "vf-dev03-modules-v0.1.1.zip": (48138, "c2d4d60dac4bbfc194278ec12e798edb2bcef4f62f397611fd47d6623719914a"),
    "vf-dev03-starters-v0.1.1.zip": (59406, "643355f5fb6d6f815fdc64ba81622714bd927d4e5fa308e0a2380e4c7f1e603e"),
    "RELEASE_PROVENANCE.json": (1520, "a82b9a930390d2e73c15e15b8a33d67870e268abc1e67b3ef6b362d0d99b8182"),
    "SHA256SUMS": (551, "b7416c654c8943f0c304b65b9cfe94682e1b7ef0a92490a0bb34bd98633e23dc"),
}
PRIVATE = pathlib.Path(".private-dev03-hold").resolve()
TMP = pathlib.Path(os.environ["RUNNER_TEMP"]) / ("dev03-v011-publisher-" + os.environ["GITHUB_RUN_ID"])
CONTROL = {".github/workflows/dev03-v011-exact-private-publisher.yml", "scripts/temporary_dev03_v011_exact_publisher.py", "scripts/dev03-v011-exact-publisher-spec.json"}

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
         p["head"]["ref"] == "temporary/dev03-v011-exact-publisher-20261209" and
         p["base"]["ref"] == "main" and p["state"] == "open" and p["draft"] is False and
         p["title"] == "release(DEV03): v0.1.1 fd7825ce HOLD-de113cc4 OWNER-FORMAL-GO" and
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
    pr = api(BASE + "/pulls/7")
    need(pr.get("merged") is True and pr.get("merge_commit_sha") == SOURCE and
         pr["base"]["repo"]["id"] == RID and pr["base"]["ref"] == "main", "MERGED_SOURCE")
    need(api(BASE+"/git/commits/"+SOURCE)["tree"]["sha"] == TREE and
         api(BASE+"/git/ref/heads/main")["object"]["sha"] == SOURCE, "MAIN_SOURCE_TREE")
    need(api(BASE+"/git/ref/heads/retention/dev03-v011-main-originals-20261209")["object"]["sha"] == HOLD, "HOLD_REF")
    run = api(PUBLIC + "/actions/runs/48253680874")
    jobs = api(PUBLIC + "/actions/runs/48253680874/jobs")["jobs"]
    need(run.get("conclusion") == "success" and any(j.get("id") == 148130024935 and
         j.get("conclusion") == "success" and j.get("steps") for j in jobs), "ORIGINAL_ADMISSION_RUN")

def absent():
    need(api(BASE + "/git/ref/tags/" + TAG, missing=True) is None and
         api(BASE + "/releases/tags/" + TAG, missing=True) is None and
         all(r.get("tag_name") != TAG for r in api(BASE + "/releases?per_page=100")), "TAG_OR_RELEASE_EXISTS")

def exact_original():
    need(gt("rev-parse","HEAD") == HOLD and gt("rev-parse","HEAD^{tree}") == HOLD_TREE and
         gt("show","-s","--format=%P","HEAD") == SOURCE and gt("rev-parse",SOURCE+"^{tree}") == TREE and
         gt("show",SOURCE+":VERSION") == VERSION and gt("diff","--name-only",SOURCE,HOLD) == BUNDLE, "HOLD_SOURCE_TREE")
    orig = PRIVATE / BUNDLE
    need(orig.is_file() and not orig.is_symlink() and gt("hash-object",str(orig)) == BLOB and
         gt("rev-parse",HOLD+":"+BUNDLE) == BLOB, "ORIGINAL_BLOB")
    b = orig.read_bytes()
    need(len(b) == SIZE and sha(b) == DIGEST,"ORIGINAL_BUNDLE")
    result = {}
    with zipfile.ZipFile(orig) as z:
        need(z.testzip() is None and len(z.namelist()) == 8 and
             set(z.namelist()) == set(FILES)|{"HANDOFF.json"},"BUNDLE_INVENTORY")
        h = json.loads(z.read("HANDOFF.json"))
        need(h["source"] == SOURCE and h["tree"] == TREE and h["version"] == VERSION and
             h["run"] == 48252887977 and len(h["files"]) == 7 and
             {x["path"]:(x["bytes"],x["sha256"]) for x in h["files"]} == FILES,"HANDOFF_IDENTITY")
        for n,(size,digest) in FILES.items():
            data=z.read(n)
            need(len(data)==size and sha(data)==digest,"ORIGINAL_FILE_"+n)
            result[n]=data
    m=json.loads(result["RELEASE_PROVENANCE.json"])
    need(m["schema"]=="vf.dev03.artifact-manifest/1" and m["version"]==VERSION and
         m["source_sha"]==SOURCE and m["tree_sha"]==TREE and len(m["assets"])==5 and
         {a["filename"]:(a["bytes"],a["sha256"]) for a in m["assets"]}==
         {n:v for n,v in FILES.items() if n.endswith(".zip")},"RELEASE_PROVENANCE")
    sums=result["SHA256SUMS"].decode().splitlines()
    need(len(sums)==6 and dict((n,h) for h,n in (l.split("  ",1) for l in sums))==
         {n:v[1] for n,v in FILES.items() if n!="SHA256SUMS"},"SHA256SUMS")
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
    print("DEV03_V011_EXACT_ORIGINAL_READ_ADMISSION=PASS")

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
    print("DEV03_V011_UPLOADED_ASSET_ID="+str(a["id"])+";NAME="+n)
    return a["id"]

def check_assets(rel,ids):
    a=rel["assets"]
    need(len(a)==7 and {x["name"] for x in a}==set(FILES) and len({x["id"] for x in a})==7,"ASSET_SET")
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
    notes=("VF WordPress Engineering Assets v0.1.1. Optional private development-time source library.\n\n"
           "Repository ID: 1486357369\nSource: "+SOURCE+"\nTree: "+TREE+"\nPrivate Hold: "+HOLD+
           "\nOriginal hold bytes: "+str(SIZE)+"\nSHA256: "+DIGEST+
           "\n\nPermanent update identity adopts exact SYS02 Update Core PHP v1.1.0 (Release 474811638, Asset 854241004). "
           "Native WordPress Update URI, slug, settings, namespaces and authorization remain stable. "
           "Trusted channel and product Repository IDs, formal Release/Asset identity and exact download bytes are required; no fallback from permanent mode to legacy. "
           "Historical v0.1.0 clients and assets remain unchanged. "
           "For APP101-APP103 use vf-dev03-modules-v0.1.1.zip and its developer guide, select updates with the actual component slug and namespace, "
           "and independently review integration, update/recovery, configuration and data preservation. "
           "Starter SDK is for new development; demo ZIPs are not consumer production updates. "
           "No consumer adoption, channel activation, Production or Migration authorized.")
    rel=api(BASE+"/releases","POST",{"tag_name":TAG,"target_commitish":SOURCE,
         "name":"VF WordPress Engineering v0.1.1","body":notes,"draft":True,"prerelease":False,"make_latest":"true"})
    need(rel["draft"] is True and rel["tag_name"]==TAG and rel["target_commitish"]==SOURCE,"DRAFT_IDENTITY")
    print("DEV03_V011_DRAFT_ID="+str(rel["id"]))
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
    print("DEV03_V011_RELEASE_CREATED="+str(final["id"]))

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
        print("DEV03_V011_REMOTE_ASSET=PASS;RELEASE="+str(rel["id"])+";ASSET="+str(a["id"])+";NAME="+n+";BYTES="+str(len(b))+";SHA256="+sha(b))
    print("DEV03_V011_FORMAL_PRIVATE_TAG_SEVEN_ORIGINAL_REMOTE_BYTES=PASS")

if __name__=="__main__":
    try:
        {"verify":stage,"issue":issue,"readback":readback}[sys.argv[1]]()
    except Exception as e:
        reason=str(e) if isinstance(e,ValueError) else type(e).__name__
        print("DEV03_V011_STOP="+(reason if re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",reason) else "CONTROL_FAILURE"))
        sys.exit(1)
