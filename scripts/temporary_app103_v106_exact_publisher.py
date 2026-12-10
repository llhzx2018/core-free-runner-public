"""One-time approved APP103 v1.25.106 exact retained original issuance."""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

REPO = "llhzx2018/app-wp-m3u8"
REPO_ID = 1332775875
BASE = "repos/" + REPO
PUBLIC = "repos/llhzx2018/system-runner-public"
SOURCE = "643df46fdae4cbcecc5ce709d6f6f61f4a295293"
TREE = "f5e58699d9a032ed9a4e5492d35172a538c5627a"
MAIN = SOURCE
BUILD = "c798c075a4d2321ca590cb4a01ab091f59a050dd"
CANDIDATE_HOLD = "a781fca87053f53615941bd6ab2c454790f9fb5d"
HOLD = "693dd576ee5928aecc152dff313ff7cfc00cebda"
HOLD_TREE = "4a2175585367e0f760cfdf87e2d52eafcbeb5151"
TAG = "v1.25.106"
PRIVATE = pathlib.Path(".private-app103-hold").resolve()
ORIG = PRIVATE / ".retention/APP103-v1.25.106-c798c075-originals-NOT-ISSUED"
TMP = pathlib.Path(os.environ["RUNNER_TEMP"]) / ("app103-v106-publisher-" + os.environ["GITHUB_RUN_ID"])
PACKAGE = "vf-tools-m3u8_V1.25.106.zip"
PACKAGE_BYTES = 3860861
PACKAGE_SHA = "6f85cad25d8a694ff9cfbf9a50bba01c4dd9f7426e8ecd5f43a406b75cc147fc"
ASSETS = {PACKAGE, "SHA256SUMS", "RELEASE_PROVENANCE.json"}
def need(ok, code):
    if not ok:
        raise ValueError(code)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def command(args, data=None, timeout=120):
    p = subprocess.run(args, input=data, capture_output=True, timeout=timeout)
    if p.returncode:
        raise ValueError("COMMAND_FAILED_" + str(p.returncode))
    return p.stdout

def api(path, method="GET", data=None, missing=False):
    args = ["gh", "api", path, "-X", method]
    p = subprocess.run(args + (["--input", "-"] if data is not None else []),
                       input=json.dumps(data).encode() if data is not None else None,
                       capture_output=True, timeout=120)
    if p.returncode:
        if missing and b"HTTP 404" in p.stderr:
            return None
        import re
        m = re.search(rb"HTTP ([0-9]{3})", p.stderr)
        raise ValueError("API_HTTP_" + (m[1].decode() if m else "UNKNOWN"))
    return json.loads(p.stdout)

def git(*args):
    return command(["git", "-C", str(PRIVATE), *args]).decode().strip()

def scope():
    r = api(BASE)
    need(r.get("id") == REPO_ID and r.get("full_name") == REPO and r.get("private") is True
         and r.get("default_branch") == "main", "PRIVATE_REPOSITORY_IDENTITY")
    return r


def read_admission():
    scope()
    pr = api(BASE + "/pulls/205")
    need(pr.get("merged") is True and pr.get("merge_commit_sha") == SOURCE
         and pr["base"]["repo"]["id"] == REPO_ID and pr["base"]["ref"] == "main", "MERGED_PRODUCT_SOURCE")
    need(pr.get("head", {}).get("sha") == BUILD, "BUILD_SOURCE")
    need(api(BASE + "/git/commits/" + BUILD)["tree"]["sha"] == TREE, "BUILD_TREE")
    cmp = api(BASE + "/compare/" + BUILD + "..." + SOURCE)
    need(cmp.get("files") == [], "FULL_TREE_COMPARE")
    need(api(BASE + "/git/commits/" + SOURCE)["tree"]["sha"] == TREE, "SOURCE_TREE")
    need(api(BASE + "/git/ref/heads/main")["object"]["sha"] == MAIN, "MAIN_CHANGED")
    for rid, jid in ((48467950919,148884664215),(48469261431,148889035536),(48466949852,148881277674)):
        run = api(PUBLIC + "/actions/runs/" + str(rid))
        jobs = api(PUBLIC + "/actions/runs/" + str(rid) + "/jobs")["jobs"]
        need(run.get("conclusion") == "success" and any(j.get("id") == jid and
             j.get("conclusion") == "success" and j.get("steps") for j in jobs), "QUALIFICATION_RUN")

def retained():
    need(git("rev-parse", "HEAD") == HOLD and git("rev-parse", "HEAD^{tree}") == HOLD_TREE, "HOLD")
    need(git("rev-list", "--parents", "-n", "1", "HEAD").split() == [HOLD,SOURCE], "HOLD_PARENT")
    need(git("rev-parse", SOURCE + "^{tree}") == TREE and
         git("show", SOURCE + ":VERSION").strip() == "1.25.106", "SOURCE_VERSION")
    need(ORIG.is_dir() and not ORIG.is_symlink(), "HOLD_DIRECTORY")
    receipt = json.loads((ORIG/"HOLD.json").read_bytes())
    need(receipt["source"] == BUILD and receipt["tree"] == TREE and receipt["issued"] is False, "HOLD_RECEIPT")
    paths = [p["path"] for p in receipt["parts"]]
    need(paths == [f"part-{i:02}.bin" for i in range(1,9)], "PART_INVENTORY")
    names = set(paths+["HOLD.json","FORMAL_SOURCE_BINDING.json"])
    need({p.name for p in ORIG.iterdir()} == names, "HOLD_INVENTORY")
    need(set(git("diff","--name-only","HEAD^","HEAD").splitlines()) ==
         {str((ORIG/n).relative_to(PRIVATE)) for n in names}, "HOLD_SCOPE")
    pieces = []
    for p in receipt["parts"]:
        f = ORIG/p["path"]
        need(f.is_file() and not f.is_symlink(), "PART_FILE")
        raw = f.read_bytes()
        need(len(raw)==p["bytes"] and sha(raw)==p["sha256"] and git("hash-object",str(f))==p["git_blob"], "PART_BYTES")
        pieces.append(raw)
    raw = b"".join(pieces)
    need(len(raw)==3861851 and sha(raw)=="4e6bfd0f2e0a5b3319c07db528cbe9b12accd1dd232154049a2a6db5000e523a" and
         hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes([0])+raw).hexdigest()=="35cb77e44b85319c6096e62242c6c48f4a501413", "BUNDLE_BYTES")
    import io
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(set(z.namelist())==ASSETS and len(z.namelist())==3 and z.testzip() is None, "BUNDLE_CONTENT")
        data={n:z.read(n) for n in ASSETS}
    need(len(data[PACKAGE])==PACKAGE_BYTES and sha(data[PACKAGE])==PACKAGE_SHA, "PACKAGE_BYTES")
    p=json.loads(data["RELEASE_PROVENANCE.json"])
    need(p["source"]==BUILD and p["tree"]==TREE and p["runtime_files"]==594 and
         p["runtime_fingerprint"]=="af162be504df313b8277fd38e00b27b0d38d70f90239f254f95f97fa3ed3d5db"
         and p["asset_sha256"]==PACKAGE_SHA and p["issued"] is False, "PROVENANCE")
    need(data["SHA256SUMS"].decode().strip()==PACKAGE_SHA+"  "+PACKAGE, "CHECKSUM_FILE")
    binding = (ORIG/"FORMAL_SOURCE_BINDING.json").read_bytes()
    need(git("hash-object", str(ORIG/"FORMAL_SOURCE_BINDING.json")) == "8e158832cd4223c83321acc07b8ca2c57f35898d", "BINDING_BLOB")
    b = json.loads(binding)
    need(b["source"] == SOURCE and b["tree"] == TREE and b["build_source"] == BUILD and b["build_tree"] == TREE
         and b["original_candidate_hold"] == CANDIDATE_HOLD and b["repository_id"] == REPO_ID
         and b["asset_sha256"] == PACKAGE_SHA and b["asset_bytes"] == PACKAGE_BYTES
         and b["original_candidate_provenance_sha256"] == sha(data["RELEASE_PROVENANCE.json"])
         and b["issued"] is False, "FORMAL_SOURCE_BINDING")
    # Exact original candidate provenance remains immutable inside the retained bundle.
    # The separately retained formal-source binding is the release provenance.
    data["RELEASE_PROVENANCE.json"] = binding
    return data

def stage():
    read_admission()
    data = retained()
    need(api(BASE+"/git/ref/tags/"+TAG, missing=True) is None and
         api(BASE+"/releases/tags/"+TAG, missing=True) is None, "ALREADY_ISSUED")
    TMP.mkdir(mode=0o700,exist_ok=False)
    for n,b in data.items():
        (TMP/n).write_bytes(b)
    expected={n:[len(b),sha(b)] for n,b in data.items()}
    (TMP/"admitted.json").write_text(json.dumps({"run":os.environ["GITHUB_RUN_ID"],"source":SOURCE,
        "tree":TREE,"hold":HOLD,"assets":expected},sort_keys=True))
    print("APP103_V106_EXACT_ORIGINAL_READ_ADMISSION=PASS")

def staged():
    data=retained()
    m=json.loads((TMP/"admitted.json").read_bytes())
    need(m["run"]==os.environ["GITHUB_RUN_ID"] and m["source"]==SOURCE and m["tree"]==TREE and
         m["hold"]==HOLD and set(m["assets"])==ASSETS, "ADMISSION_MARKER")
    for n,(size,digest) in m["assets"].items():
        p=TMP/n
        need(p.is_file() and not p.is_symlink() and p.read_bytes()==data[n] and
             len(data[n])==size and sha(data[n])==digest, "STAGED_ORIGINAL")
    return m["assets"]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def upload(release_id, name, expected):
    url = "https://uploads.github.com/repos/" + REPO + "/releases/" + str(release_id) + "/assets?name=" + urllib.parse.quote(name, safe="")
    req = urllib.request.Request(url, data=(TMP/name).read_bytes(), method="POST",
          headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json",
                   "Content-Type": "application/octet-stream", "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=180) as response:
            a = json.load(response)
    except urllib.error.HTTPError as e:
        raise ValueError("UPLOAD_HTTP_" + str(e.code)) from None
    need(a["name"] == name and a["state"] == "uploaded" and a["size"] == expected[0]
         and a["digest"] == "sha256:" + expected[1], "UPLOAD_RECEIPT")
    print("APP103_V106_UPLOADED=" + name + ";ID=" + str(a["id"]))

def issue():
    expected = staged()
    r = scope()
    need(r.get("permissions", {}).get("push") is True, "EXISTING_PUBLISHER_SCOPE")
    need(api(BASE + "/git/ref/heads/main")["object"]["sha"] == MAIN, "MAIN_CHANGED")
    need(api(BASE + "/git/ref/tags/" + TAG, missing=True) is None
         and api(BASE + "/releases/tags/" + TAG, missing=True) is None, "ALREADY_ISSUED")
    print("APP103_V106_EXISTING_PUBLISHER_SCOPE=PASS")
    notes = "APP103 v1.25.106: minimal maintenance follow-up of v1.25.105; permanent identity native candidate upgrade, security rejection, rollback and retained data verified. Original ZIP and SHA256SUMS unchanged; formal-source binding preserves exact build source and original candidate provenance in Private Hold. Distribution pending separate SYS02 admission; Production manual."
    rel = api(BASE + "/releases", "POST", {"tag_name": TAG, "target_commitish": SOURCE,
         "name": "VF Tools M3U8 v1.25.106", "body": notes, "draft": True, "prerelease": False, "make_latest": "false"})
    need(rel["draft"] is True and rel["tag_name"] == TAG and rel["target_commitish"] == SOURCE, "DRAFT_IDENTITY")
    print("APP103_V106_DRAFT_ID=" + str(rel["id"]))
    tag = api(BASE + "/git/ref/tags/" + TAG, missing=True)
    if tag is None:
        tag = api(BASE + "/git/refs", "POST", {"ref": "refs/tags/" + TAG, "sha": SOURCE})
    need(tag["object"]["sha"] == SOURCE and tag["object"]["type"] == "commit", "TAG_EXACT")
    for n in sorted(ASSETS):
        upload(rel["id"], n, expected[n])
    draft = api(BASE + "/releases/" + str(rel["id"]))
    need(draft["draft"] is True and draft["target_commitish"] == SOURCE
         and {a["name"] for a in draft["assets"]} == ASSETS and len(draft["assets"]) == len(ASSETS), "DRAFT_ASSETS")
    for a in draft["assets"]:
        size, digest = expected[a["name"]]
        need(a["size"] == size and a["digest"] == "sha256:" + digest and a["state"] == "uploaded", "DRAFT_DIGEST")
    final = api(BASE + "/releases/" + str(rel["id"]), "PATCH",
                {"draft": False, "make_latest": "false", "target_commitish": SOURCE})
    need(final["draft"] is False and final["target_commitish"] == SOURCE and final["tag_name"] == TAG,
         "PUBLISHED_IDENTITY")
    print("APP103_V106_RELEASE_CREATED=" + str(final["id"]))

def readback():
    expected = staged()
    read_admission()
    tag = api(BASE + "/git/ref/tags/" + TAG)
    rel = api(BASE + "/releases/tags/" + TAG)
    need(tag["object"]["sha"] == SOURCE and tag["object"]["type"] == "commit"
         and rel["tag_name"] == TAG and rel["target_commitish"] == SOURCE
         and rel["draft"] is False and rel["prerelease"] is False, "REMOTE_RELEASE_IDENTITY")
    assets = {a["name"]: a for a in rel["assets"]}
    need(set(assets) == ASSETS and len(rel["assets"]) == len(ASSETS), "REMOTE_ASSETS")
    for n, a in sorted(assets.items()):
        b = command(["gh", "api", BASE + "/releases/assets/" + str(a["id"]),
                     "-H", "Accept: application/octet-stream"], timeout=180)
        size, digest = expected[n]
        need(b == (TMP/n).read_bytes() and len(b) == size and sha(b) == digest
             and a["size"] == size and a["digest"] == "sha256:" + digest and a["state"] == "uploaded",
             "REMOTE_BYTES")
        print("APP103_V106_REMOTE_ASSET=" + n + ";ID=" + str(a["id"]) +
              ";BYTES=" + str(size) + ";SHA256=" + digest)
    print("APP103_V106_FORMAL_RELEASE_REMOTE_BYTES=PASS;RELEASE=" + str(rel["id"]))

if __name__ == "__main__":
    try:
        {"verify": stage, "issue": issue, "readback": readback}[sys.argv[1]]()
    except Exception as e:
        print("APP103_V106_STOP=" + (str(e)[:100] if isinstance(e, ValueError) else type(e).__name__))
        sys.exit(1)
