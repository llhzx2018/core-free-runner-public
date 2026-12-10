"""One-use exact APP102 v1.21.1121 Private publication; isolated existing Publisher pattern."""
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

REPO = "llhzx2018/app-wp-ops"
BASE = "repos/" + REPO
PUBLIC = "repos/llhzx2018/system-runner-public"
RID = 1332776051
SOURCE = "53287df61571e56ce27a2036078722acffdfb60a"
TREE = "01f29191ce7b49ce8db5946de5bbbdc0a020b543"
HOLD = "69f3fc7c84dca69902b1b0d6d4576ded3af82555"
HOLD_TREE = "290c81fa987889985b05f9162df871d931d454f0"
VERSION = "1.21.1121"
TAG = "v" + VERSION
BUNDLE = ".retention/APP102-v1.21.1121-main-53287df6-originals-NOT-ISSUED"
SIZE = 3603999
DIGEST = "fb7474e960cfa93b4f34c82b493f6ab60406c154317df80c99693d2f7aa4ff39"
BLOB = "bc1e5a71d8e7d5cc0263e7696408e9a9f1dffe4f"
PACKAGE = "vf-tools-ops_V1.21.1121.zip"
PACKAGE_SIZE = 3602842
PACKAGE_SHA = "aa2292b53cb9be1f260c419d1428a38474cd85b7dd1f155f6622cf63616a4931"
NAMES = {PACKAGE, "RELEASE_PROVENANCE.json", "SHA256SUMS"}
FILES = {}
PRIVATE = pathlib.Path(".private-app102-hold").resolve()
TMP = pathlib.Path(os.environ["RUNNER_TEMP"]) / ("app102-v1121-publisher-" + os.environ["GITHUB_RUN_ID"])
CONTROL = {".github/workflows/app102-v1121-exact-private-publisher.yml", "scripts/temporary_app102_v1121_exact_publisher.py", "scripts/app102-v1121-exact-publisher-spec.json"}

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
         p["head"]["ref"] == "temporary/app102-v1121-exact-publisher-20261210" and
         p["base"]["ref"] == "main" and p["state"] == "open" and p["draft"] is False and
         p["title"] == "release(APP102): v1.21.1121 53287df6 HOLD-69f3fc7c OWNER-FORMAL-GO" and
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
    pr = api(BASE + "/pulls/447")
    need(pr.get("merged") is True and pr.get("merge_commit_sha") == SOURCE and
         pr["base"]["repo"]["id"] == RID and pr["base"]["ref"] == "main", "MERGED_SOURCE")
    need(api(BASE+"/git/commits/"+SOURCE)["tree"]["sha"] == TREE and
         api(BASE+"/git/ref/heads/main")["object"]["sha"] == SOURCE, "MAIN_SOURCE_TREE")
    need(api(BASE+"/git/ref/heads/retention/app102-v1121-main-53287df6-originals")["object"]["sha"] == HOLD, "HOLD_REF")
    run = api(PUBLIC + "/actions/runs/48468905231")
    jobs = api(PUBLIC + "/actions/runs/48468905231/jobs")["jobs"]
    need(run.get("conclusion") == "success" and any(j.get("id") == 148887838834 and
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
    receipt=json.loads((folder/"HOLD.json").read_bytes())
    parts=receipt["parts"]
    names=[p["path"] for p in parts]
    need(names==[f"part-{i:02}.bin" for i in range(1,9)] and
         receipt["source"]==SOURCE and receipt["tree"]==TREE and receipt["issued"] is False and
         receipt["asset_sha256"]==PACKAGE_SHA and receipt["asset_bytes"]==PACKAGE_SIZE and
         receipt["bundle_sha256"]==DIGEST and receipt["bundle_bytes"]==SIZE,"HOLD_RECEIPT")
    expected={BUNDLE+"/"+name for name in names+["HOLD.json"]}
    need(set(gt("diff","--name-only",SOURCE,HOLD).splitlines())==expected and
         set(x.name for x in folder.iterdir())==set(names+["HOLD.json"]),"HOLD_INVENTORY")
    chunks=[]
    for part in parts:
        p=folder/part["path"]
        need(p.is_file() and not p.is_symlink(),"ORIGINAL_PART_PATH")
        b=p.read_bytes()
        blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        need(len(b)==part["bytes"] and sha(b)==part["sha256"] and blob==part["git_blob"] and
             gt("rev-parse",HOLD+":"+BUNDLE+"/"+part["path"])==blob,"ORIGINAL_PART_BYTES")
        chunks.append(b)
    b=b"".join(chunks)
    need(len(b)==SIZE and sha(b)==DIGEST and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==BLOB,"ORIGINAL_BUNDLE")
    import io
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        need(z.testzip() is None and len(z.namelist())==3 and set(z.namelist())==NAMES,"BUNDLE_INVENTORY")
        result={n:z.read(n) for n in NAMES}
    need(len(result[PACKAGE])==PACKAGE_SIZE and sha(result[PACKAGE])==PACKAGE_SHA,"ORIGINAL_PACKAGE")
    m=json.loads(result["RELEASE_PROVENANCE.json"])
    need(m["source"]==SOURCE and m["tree"]==TREE and m["version"]==VERSION and
         m["asset_bytes"]==PACKAGE_SIZE and m["asset_sha256"]==PACKAGE_SHA and
         m["runtime_files"]==1000 and m["runtime_fingerprint"]=="c5df182511c176865cbaa4533a5d6b759102b429abb6dc51476456b63dac6021" and
         m["issued"] is False,"RELEASE_PROVENANCE")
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
    print("APP102_V1121_EXACT_ORIGINAL_READ_ADMISSION=PASS")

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
    print("APP102_V1121_UPLOADED_ASSET_ID="+str(a["id"])+";NAME="+n)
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
    notes=("VF Tools Ops v1.21.1121 — permanent update identity maintenance.\n\n"
           "Repository ID: "+str(RID)+"\nSource: "+SOURCE+"\nTree: "+TREE+"\nPrivate Hold: "+HOLD+
           "\nOriginal package: "+PACKAGE+"\nBytes: "+str(PACKAGE_SIZE)+"\nSHA256: "+PACKAGE_SHA+
           "\n\nMinimal version-only maintenance from the official v1.21.1120 permanent-identity client. "
           "The shared update SDK, Repository IDs, vf-ops slug, physical plugin path, Update URI, S01-C02 protocol ID, schema 6.0.0, authorization, settings and business code are unchanged. "
           "Actual isolated native Plugin Upgrader from unmodified official 1120 to exact 1121 candidate, verified backup, 48 business tables and state retention passed; the unissued target provider was simulated. "
           "Actual official-channel online apply remains a separate SYS02 gate. No automatic Production or Migration. "
           "Original provenance and checksum files are retained byte-for-byte; their issued=false field describes the pre-issuance build, not current Release state.")
    rel=api(BASE+"/releases","POST",{"tag_name":TAG,"target_commitish":SOURCE,
         "name":"VF Tools Ops v1.21.1121","body":notes,"draft":True,"prerelease":False,"make_latest":"true"})
    need(rel["draft"] is True and rel["tag_name"]==TAG and rel["target_commitish"]==SOURCE,"DRAFT_IDENTITY")
    print("APP102_V1121_DRAFT_ID="+str(rel["id"]))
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
    print("APP102_V1121_RELEASE_CREATED="+str(final["id"]))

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
        print("APP102_V1121_REMOTE_ASSET=PASS;RELEASE="+str(rel["id"])+";ASSET="+str(a["id"])+";NAME="+n+";BYTES="+str(len(b))+";SHA256="+sha(b))
    print("APP102_V1121_FORMAL_PRIVATE_TAG_THREE_ORIGINAL_REMOTE_BYTES=PASS")

if __name__=="__main__":
    try:
        {"verify":stage,"issue":issue,"readback":readback}[sys.argv[1]]()
    except Exception as e:
        reason=str(e) if isinstance(e,ValueError) else type(e).__name__
        print("APP102_V1121_STOP="+(reason if re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",reason) else "CONTROL_FAILURE"))
        sys.exit(1)
