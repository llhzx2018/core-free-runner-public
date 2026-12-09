"""One-time exact SYS02 module publication; reuse APP07 isolated Publisher pattern."""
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

REPO = "llhzx2018/system-updates"
BASE = "repos/" + REPO
PUBLIC = "repos/llhzx2018/system-runner-public"
RID = 1334867234
SOURCE = "46d2987c529638e2bf47c6c11d98f784c1fe92f6"
TREE = "323608178c254769286e3e001eeb3e53ccd798b6"
HOLD = "f5fa61be0d2dd05de31140b9683d42e2b7929dc6"
HOLD_TREE = "95516400d1d207e400bc05e8aa71f9c8b5778410"
TAG = "update-core-php-v1.1.0"
VERSION = "1.1.0"
MODULE = "vf-update-core-php"
NAME = "vf-update-core-php-v1.1.0.zip"
SIZE = 73663
DIGEST = "24df4504bc1b57acb4fc3a6b3604a01ae1cee52036282b2841ada5b502221809"
BLOB = "24b5455449a2703d8eb4698e59419487db96cf0c"
PRIVATE = pathlib.Path(".private-sys02-hold").resolve()
ORIG = PRIVATE / "release-hold" / NAME
TMP = pathlib.Path(os.environ["RUNNER_TEMP"]) / ("sys02-v110-publisher-" + os.environ["GITHUB_RUN_ID"])
PAYLOAD = {
    "README.md": "update-core/php/README.md",
    "VERSION": "update-core/php/VERSION",
    "UPDATE_PROTOCOL_V1.md": "docs/UPDATE_PROTOCOL_V1.md",
    "schemas/update-manifest-v1.schema.json": "schemas/update-manifest-v1.schema.json",
    "schemas/wp-component-1.0.schema.json": "schemas/wp-component-1.0.schema.json",
    "src/GitHubClient.php": "update-core/php/src/GitHubClient.php",
    "src/RepositoryIdentity.php": "update-core/php/src/RepositoryIdentity.php",
    "src/UpdateAdapter.php": "update-core/php/src/UpdateAdapter.php",
    "src/UpdateCore.php": "update-core/php/src/UpdateCore.php",
}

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

def git(*args):
    return command(["git", "-C", str(PRIVATE), *args])

def gt(*args):
    return git(*args).decode().strip()

def scope():
    r = api(BASE)
    need(r.get("id") == RID and r.get("full_name") == REPO and
         r.get("private") is True and r.get("default_branch") == "main",
         "PRIVATE_REPOSITORY_IDENTITY")
    return r

def exact_original():
    need(gt("rev-parse", "HEAD") == HOLD and gt("rev-parse", "HEAD^{tree}") == HOLD_TREE,
         "HOLD_IDENTITY")
    need(gt("rev-parse", HOLD + "^") == SOURCE and gt("rev-parse", SOURCE + "^{tree}") == TREE,
         "HOLD_PARENT_SOURCE_TREE")
    need(gt("show", SOURCE + ":VERSION") == "1.3.0" and
         gt("show", SOURCE + ":update-core/php/VERSION") == VERSION, "VERSION")
    need(ORIG.is_file() and not ORIG.is_symlink() and
         gt("hash-object", str(ORIG)) == BLOB and
         gt("rev-parse", HOLD + ":release-hold/" + NAME) == BLOB, "ORIGINAL_BLOB")
    b = ORIG.read_bytes()
    need(len(b) == SIZE and sha(b) == DIGEST, "ORIGINAL_BYTES")
    m = json.loads((ORIG.parent / "MODULE_CANDIDATE.json").read_bytes())
    expected = {"module": MODULE, "version": VERSION, "source": SOURCE, "tree": TREE,
                "repository_id": RID, "asset": NAME, "bytes": SIZE, "sha256": DIGEST,
                "status": "PRE_RELEASE_PRIVATE_HOLD"}
    need(all(m.get(k) == v for k, v in expected.items()), "HOLD_MANIFEST")
    with zipfile.ZipFile(ORIG) as z:
        need(z.testzip() is None and len(z.namelist()) == len(PAYLOAD) + 1 and
             set(z.namelist()) == set(PAYLOAD) | {"MODULE_MANIFEST.json"}, "ZIP_INVENTORY")
        p = json.loads(z.read("MODULE_MANIFEST.json"))
        need(all(p.get(k) == expected[k] for k in ("module", "version", "source", "tree", "repository_id")),
             "ZIP_MANIFEST_IDENTITY")
        need(len(p["files"]) == len(PAYLOAD) and {f["path"] for f in p["files"]} == set(PAYLOAD),
             "ZIP_PAYLOAD_MANIFEST")
        for f in p["files"]:
            name = f["path"]
            source_path = PAYLOAD[name]
            data = z.read(name)
            need(f["source_path"] == source_path and
                 f["git_blob"] == gt("rev-parse", SOURCE + ":" + source_path) and
                 len(data) == f["bytes"] and sha(data) == f["sha256"] and
                 data == git("show", SOURCE + ":" + source_path), "ZIP_EXACT_SOURCE_PAYLOAD")
    return b

def read_admission():
    scope()
    pr = api(BASE + "/pulls/1006")
    need(pr.get("merged") is True and pr.get("merge_commit_sha") == SOURCE and
         pr["base"]["repo"]["id"] == RID and pr["base"]["ref"] == "main", "MERGED_SOURCE")
    need(api(BASE + "/git/commits/" + SOURCE)["tree"]["sha"] == TREE and
         api(BASE + "/git/ref/heads/main")["object"]["sha"] == SOURCE, "MAIN_SOURCE_TREE")
    run = api(PUBLIC + "/actions/runs/48238150789")
    jobs = api(PUBLIC + "/actions/runs/48238150789/jobs")["jobs"]
    need(run.get("conclusion") == "success" and
         any(j.get("id") == 148078275880 and j.get("conclusion") == "success" and
             j.get("steps") for j in jobs), "QUALIFICATION_RUN")

def absent():
    need(api(BASE + "/git/ref/tags/" + TAG, missing=True) is None and
         api(BASE + "/releases/tags/" + TAG, missing=True) is None and
         all(r.get("tag_name") != TAG for r in api(BASE + "/releases?per_page=100")),
         "TAG_OR_RELEASE_EXISTS")

def stage():
    data = exact_original()
    read_admission()
    absent()
    TMP.mkdir(mode=0o700, exist_ok=False)
    (TMP / NAME).write_bytes(data)
    (TMP / "admitted.json").write_text(json.dumps({"run": os.environ["GITHUB_RUN_ID"],
        "source": SOURCE, "tree": TREE, "hold": HOLD, "bytes": SIZE, "sha256": DIGEST}))
    print("SYS02_V110_EXACT_ORIGINAL_READ_ADMISSION=PASS")

def staged():
    p = TMP / NAME
    m = json.loads((TMP / "admitted.json").read_bytes())
    need(m == {"run": os.environ["GITHUB_RUN_ID"], "source": SOURCE, "tree": TREE,
               "hold": HOLD, "bytes": SIZE, "sha256": DIGEST}, "ADMISSION_MARKER")
    need(p.is_file() and not p.is_symlink(), "STAGED_FILE")
    b = p.read_bytes()
    need(len(b) == SIZE and sha(b) == DIGEST and b == ORIG.read_bytes(), "STAGED_ORIGINAL_BYTES")
    return b

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def upload(release_id, b):
    url = "https://uploads.github.com/repos/" + REPO + "/releases/" + str(release_id) + "/assets?name=" + urllib.parse.quote(NAME, safe="")
    req = urllib.request.Request(url, data=b, method="POST",
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/octet-stream", "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=180) as response:
            a = json.load(response)
    except urllib.error.HTTPError as e:
        raise ValueError("UPLOAD_HTTP_" + str(e.code)) from None
    need(a["name"] == NAME and a["state"] == "uploaded" and a["size"] == SIZE and
         a["digest"] == "sha256:" + DIGEST, "UPLOAD_RECEIPT")
    print("SYS02_V110_UPLOADED_ASSET_ID=" + str(a["id"]))
    return a["id"]

def issue():
    b = staged()
    r = scope()
    need(r.get("permissions", {}).get("push") is True, "EXISTING_PUBLISHER_SCOPE")
    need(api(BASE + "/git/ref/heads/main")["object"]["sha"] == SOURCE, "MAIN_CHANGED")
    absent()
    print("SYS02_V110_EXISTING_PUBLISHER_SCOPE=PASS")
    notes = (
        "Independent PHP Update Core module v1.1.0; SYS02 root VERSION remains 1.3.0.\n\n"
        "Repository ID: 1334867234\nSource: " + SOURCE + "\nTree: " + TREE +
        "\nPrivate hold: " + HOLD + "\nOriginal asset: " + NAME + "\nBytes: " +
        str(SIZE) + "\nSHA256: " + DIGEST + "\n\n"
        "DEV02 and APP: pin this version, vendor the PHP src classes and APP schema, "
        "retain product credential store, transaction adapter and package gates.\n"
        "DEV03 and WordPress: reuse RepositoryIdentity, GitHubClient and WP schema; retain native Update URI, slug, Upgrader, recovery and package gate.\n"
        "Permanent mode: bind trusted channel/product repository IDs, use GitHubClient::forPermanent and the same verified download instance; no fallback to Legacy. "
        "Legacy mode is explicit and existing channels are unchanged. See included README and UPDATE_PROTOCOL_V1.md section 11.\n\n"
        "No historical channel activation, Production or Migration. Consumer adoption remains independent."
    )
    rel = api(BASE + "/releases", "POST", {"tag_name": TAG, "target_commitish": SOURCE,
         "name": "VF Update Core PHP v1.1.0", "body": notes, "draft": True, "prerelease": False,
         "make_latest": "false"})
    need(rel["draft"] is True and rel["tag_name"] == TAG and rel["target_commitish"] == SOURCE,
         "DRAFT_IDENTITY")
    print("SYS02_V110_DRAFT_ID=" + str(rel["id"]))
    tag = api(BASE + "/git/ref/tags/" + TAG, missing=True)
    if tag is None:
        tag = api(BASE + "/git/refs", "POST", {"ref": "refs/tags/" + TAG, "sha": SOURCE})
    need(tag["object"]["sha"] == SOURCE and tag["object"]["type"] == "commit", "TAG_EXACT")
    aid = upload(rel["id"], b)
    draft = api(BASE + "/releases/" + str(rel["id"]))
    need(draft["draft"] is True and draft["target_commitish"] == SOURCE and
         len(draft["assets"]) == 1, "DRAFT_ASSETS")
    a = draft["assets"][0]
    need(a["id"] == aid and a["name"] == NAME and a["size"] == SIZE and
         a["digest"] == "sha256:" + DIGEST and a["state"] == "uploaded", "DRAFT_ASSET_IDENTITY")
    final = api(BASE + "/releases/" + str(rel["id"]), "PATCH",
                {"draft": False, "make_latest": "false", "target_commitish": SOURCE})
    need(final["draft"] is False and final["prerelease"] is False and
         final["target_commitish"] == SOURCE and final["tag_name"] == TAG, "PUBLISHED_IDENTITY")
    print("SYS02_V110_RELEASE_CREATED=" + str(final["id"]))

def readback():
    expected = staged()
    read_admission()
    tag = api(BASE + "/git/ref/tags/" + TAG)
    rel = api(BASE + "/releases/tags/" + TAG)
    need(tag["object"]["sha"] == SOURCE and tag["object"]["type"] == "commit" and
         api(BASE + "/git/commits/" + SOURCE)["tree"]["sha"] == TREE and
         rel["tag_name"] == TAG and rel["target_commitish"] == SOURCE and
         rel["draft"] is False and rel["prerelease"] is False and len(rel["assets"]) == 1,
         "REMOTE_RELEASE_IDENTITY")
    a = rel["assets"][0]
    need(a["name"] == NAME and a["size"] == SIZE and a["digest"] == "sha256:" + DIGEST and
         a["state"] == "uploaded", "REMOTE_ASSET_IDENTITY")
    b = command(["gh", "api", BASE + "/releases/assets/" + str(a["id"]),
                 "-H", "Accept: application/octet-stream"], timeout=180)
    need(b == expected and len(b) == SIZE and sha(b) == DIGEST, "REMOTE_ORIGINAL_BYTES")
    print("SYS02_V110_REMOTE_BYTES=PASS;RELEASE=" + str(rel["id"]) + ";ASSET=" +
          str(a["id"]) + ";BYTES=" + str(SIZE) + ";SHA256=" + DIGEST)

if __name__ == "__main__":
    try:
        {"verify": stage, "issue": issue, "readback": readback}[sys.argv[1]]()
    except Exception as e:
        print("SYS02_V110_STOP=" + (str(e)[:100] if isinstance(e, ValueError) else type(e).__name__))
        sys.exit(1)
