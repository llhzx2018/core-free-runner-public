"""Exact, one-time APP07 original-byte issuance. No build, no channel or site write."""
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

REPO = "llhzx2018/app-start-new"
REPO_ID = 1467167617
BASE = "repos/" + REPO
PUBLIC = "repos/llhzx2018/system-runner-public"
SOURCE = "5c348e3cbfcfd60af2dc9e4ba429fd6e9e450305"
TREE = "202f4cda2bd0708066498cf114baa0e2105e4c2c"
MAIN = "fc24f90a0a889daf35dea3f9aedcc0bdf25f9874"
ORIGINAL = "d34bf353ee17d867dcfd5a70136566c5fecb0605"
HOLD = "c7e89e9b59a934c54d65fc65ee02471b4ac0b84c"
HOLD_TREE = "d309413919fc885be41022719cce838f23e70857"
TAG = "v0.1.4"
OLD_SOURCE = "bba7e96bd0c3dc7fd5ff2daea2a298efef7a7186"
PRIVATE = pathlib.Path(".private-app07-hold").resolve()
ORIG = PRIVATE / "release-inputs/v0.1.4"
TMP = pathlib.Path(os.environ["RUNNER_TEMP"]) / ("app07-v014-publisher-" + os.environ["GITHUB_RUN_ID"])
FULL = "vf-startnew-full-v0.1.4.zip"
ATOMIC = "vf-startnew-atomic-v0.1.4.zip"
NAMES = {
    FULL: (9799607, "02ee4a965b1d4e36d10af6eb58b5d27d4c3268f813f55beaca0e9b276f623b5a"),
    ATOMIC: (383043, "93b8c0076ff46df822b40d1d2668e4ac41d7a588b56e0ba71ffc58bcd11ac0ee"),
}
BLOBS = {
    FULL: "7f3482a634ae91dbdfe527da95a899bb67b18736",
    ATOMIC: "cec4c7593b7a9b76dbc9c5a1c34643a24247fd84",
    "v014-final-package.json": "a2ef22abfdc20c0dabad4a5855938836bccd3284",
    "RELEASE_PROVENANCE_CANDIDATE.json": "c79657de7500426d61d56e2e152892d4f9e895be",
    "SHA256SUMS": "df7c55ddf6cc4a483f991fb18a5a282f53b97823",
    "RELEASE_NOTES.md": "b37b8a95470c472d4da422da6dd6d07c40a67ee4",
}
ASSETS = {FULL, ATOMIC, "SHA256SUMS", "RELEASE_PROVENANCE.json"}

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

def original():
    need(git("rev-parse", "HEAD") == HOLD and git("rev-parse", "HEAD^{tree}") == HOLD_TREE, "HOLD")
    need(git("rev-parse", ORIGINAL + "^") == SOURCE and git("rev-parse", SOURCE + "^{tree}") == TREE,
         "ORIGINAL_SOURCE_PARENT")
    need(git("merge-base", ORIGINAL, HOLD) == ORIGINAL, "HOLD_ANCESTRY")
    need(git("show", SOURCE + ":VERSION").strip() == "0.1.4", "VERSION")
    need(ORIG.is_dir() and not ORIG.is_symlink() and {p.name for p in ORIG.iterdir()} == set(BLOBS),
         "ORIGINAL_INVENTORY")
    for name, blob in BLOBS.items():
        p = ORIG / name
        need(p.is_file() and not p.is_symlink() and git("hash-object", str(p)) == blob, "ORIGINAL_BLOB")
    for name, (size, digest) in NAMES.items():
        p = ORIG / name
        data = p.read_bytes()
        need(len(data) == size and sha(data) == digest, "ORIGINAL_ZIP_BYTES")
        need(git("rev-parse", ORIGINAL + ":release-inputs/v0.1.4/" + name) == BLOBS[name],
             "ORIGINAL_IMMUTABLE_BLOB")
        with zipfile.ZipFile(p) as z:
            need(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())), "ZIP_CRC")
            need(z.read("VERSION").strip() == b"0.1.4", "ZIP_VERSION")
            if name == FULL:
                m = json.loads(z.read("vf-startnew-full-manifest.json"))
                need(m.get("project") == "P01_STARTNEW" and m.get("type") == "clean-full-v1"
                     and m.get("source_sha") == SOURCE and m.get("version") == "0.1.4"
                     and m.get("installation_profile") == "normal", "FULL_MANIFEST")
            else:
                m = json.loads(z.read("vf-startnew-atomic-manifest.json"))
                need(m.get("project_key") == "P01_STARTNEW" and m.get("artifact_type") == "vf-startnew-atomic-v1"
                     and m.get("source_sha") == SOURCE and m.get("from_source_sha") == OLD_SOURCE
                     and m.get("version") == "0.1.4" and m.get("from_version") == "0.1.3", "ATOMIC_MANIFEST")
    receipt = json.loads((ORIG / "v014-final-package.json").read_bytes())
    need(receipt.get("source") == SOURCE and receipt.get("tree") == TREE and receipt.get("version") == "0.1.4"
         and receipt.get("production_authorized") is False and receipt.get("migration_authorized") is False,
         "QUALIFICATION_IDENTITY")
    p = json.loads((ORIG / "RELEASE_PROVENANCE_CANDIDATE.json").read_bytes())
    need(p.get("status") == "QUALIFIED_NOT_FORMALLY_PUBLISHED" and p.get("repository_id") == REPO_ID
         and p.get("source_sha") == SOURCE and p.get("tree_sha") == TREE
         and p["original_private_hold"]["created_commit"] == ORIGINAL
         and p["atomic"]["real_qualification_run"] == 48208675654
         and p["atomic"]["real_qualification_job"] == 147979004288, "PROVENANCE")
    need(all((p[k]["bytes"], p[k]["sha256"]) == NAMES[n] for k,n in [("full", FULL), ("atomic", ATOMIC)]),
         "PROVENANCE_ORIGINALS")
    sums = "".join(d + "  " + n + "\n" for n, (_, d) in NAMES.items()).encode()
    need((ORIG / "SHA256SUMS").read_bytes() == sums, "CHECKSUM_FILE")
    return p

def read_admission():
    scope()
    pr = api(BASE + "/pulls/117")
    need(pr.get("merged") is True and pr.get("merge_commit_sha") == SOURCE
         and pr["base"]["repo"]["id"] == REPO_ID and pr["base"]["ref"] == "main", "MERGED_PRODUCT_SOURCE")
    need(api(BASE + "/git/commits/" + SOURCE)["tree"]["sha"] == TREE, "SOURCE_TREE")
    need(api(BASE + "/git/ref/heads/main")["object"]["sha"] == MAIN, "MAIN_CHANGED")
    need(api(BASE + "/git/ref/tags/v0.1.3")["object"]["sha"] == OLD_SOURCE, "PREDECESSOR")
    run = api(PUBLIC + "/actions/runs/48208675654")
    jobs = api(PUBLIC + "/actions/runs/48208675654/jobs")["jobs"]
    need(run.get("conclusion") == "success" and any(j.get("id") == 147979004288 and
         j.get("conclusion") == "success" and j.get("steps") for j in jobs), "QUALIFICATION_RUN")
    p120 = api(BASE + "/pulls/120")
    need(p120.get("draft") is True and p120.get("merged") is False and
         p120["head"]["sha"] == "6573efa4b497d686697963aa2d8e570c0107511e", "CHANNEL_HOLD")

def stage():
    p = original()
    read_admission()
    need(api(BASE + "/git/ref/tags/" + TAG, missing=True) is None and
         api(BASE + "/releases/tags/" + TAG, missing=True) is None, "ALREADY_ISSUED")
    TMP.mkdir(mode=0o700, exist_ok=False)
    for name in (FULL, ATOMIC, "SHA256SUMS"):
        (TMP / name).write_bytes((ORIG / name).read_bytes())
    p.update(status="FORMAL_RELEASE_ISSUED_CHANNEL_PENDING", formal_release=True,
             channel_activated=False, old_client_online_upgrade_verified=False,
             release_input=HOLD)
    (TMP / "RELEASE_PROVENANCE.json").write_text(json.dumps(p, sort_keys=True, indent=2) + "\n")
    expected = {n: [len((TMP/n).read_bytes()), sha((TMP/n).read_bytes())] for n in sorted(ASSETS)}
    (TMP / "admitted.json").write_text(json.dumps({"run": os.environ["GITHUB_RUN_ID"], "source": SOURCE,
         "tree": TREE, "hold": HOLD, "assets": expected}, sort_keys=True))
    print("APP07_V014_EXACT_ORIGINAL_READ_ADMISSION=PASS")

def staged():
    original()
    m = json.loads((TMP / "admitted.json").read_bytes())
    need(m["run"] == os.environ["GITHUB_RUN_ID"] and m["source"] == SOURCE
         and m["tree"] == TREE and m["hold"] == HOLD and set(m["assets"]) == ASSETS, "ADMISSION_MARKER")
    for n, (size, digest) in m["assets"].items():
        p = TMP/n
        need(p.is_file() and not p.is_symlink() and p.stat().st_size == size and sha(p.read_bytes()) == digest,
             "STAGED_BYTES")
    for n in NAMES:
        need((TMP/n).read_bytes() == (ORIG/n).read_bytes(), "STAGED_ORIGINAL")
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
    print("APP07_V014_UPLOADED=" + name + ";ID=" + str(a["id"]))

def issue():
    expected = staged()
    r = scope()
    need(r.get("permissions", {}).get("push") is True, "EXISTING_PUBLISHER_SCOPE")
    need(api(BASE + "/git/ref/heads/main")["object"]["sha"] == MAIN, "MAIN_CHANGED")
    need(api(BASE + "/git/ref/tags/" + TAG, missing=True) is None
         and api(BASE + "/releases/tags/" + TAG, missing=True) is None, "ALREADY_ISSUED")
    print("APP07_V014_EXISTING_PUBLISHER_SCOPE=PASS")
    notes = (ORIG / "RELEASE_NOTES.md").read_text().replace(" (prepublication candidate)", "")
    notes = notes.split("STATUS: qualified issuance input only.")[0].rstrip()
    rel = api(BASE + "/releases", "POST", {"tag_name": TAG, "target_commitish": SOURCE,
         "name": "VF Start New v0.1.4", "body": notes, "draft": True, "prerelease": False, "make_latest": "false"})
    need(rel["draft"] is True and rel["tag_name"] == TAG and rel["target_commitish"] == SOURCE, "DRAFT_IDENTITY")
    print("APP07_V014_DRAFT_ID=" + str(rel["id"]))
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
    print("APP07_V014_RELEASE_CREATED=" + str(final["id"]))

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
        print("APP07_V014_REMOTE_ASSET=" + n + ";ID=" + str(a["id"]) +
              ";BYTES=" + str(size) + ";SHA256=" + digest)
    print("APP07_V014_FORMAL_RELEASE_REMOTE_BYTES=PASS;RELEASE=" + str(rel["id"]))

if __name__ == "__main__":
    try:
        {"verify": stage, "issue": issue, "readback": readback}[sys.argv[1]]()
    except Exception as e:
        print("APP07_V014_STOP=" + (str(e)[:100] if isinstance(e, ValueError) else type(e).__name__))
        sys.exit(1)
