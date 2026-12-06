#!/usr/bin/env python3
"""A03 private original Git hold one-case Public Runner: proof, then explicit Owner GO only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

OWNER = "llhzx2018"
PUBLIC = "llhzx2018/system-runner-public"
PRODUCT = "llhzx2018/vf-infra"
BRANCH = "release/a03-v2813-private-hold-onecase-20261206"
TITLE_PROOF = "verification(A03): v2.8.13 original private Git bytes, NO PUBLISH"
TITLE_GO = "release(A03): v2.8.13 00540ccf ORIGINAL-HOLD OWNER-FORMAL-GO"
HOLD = "89304da50c6b6390558ad08bc57555a731622b47"
PARENT = "7a8de4d8485254b9ab4e576be5d424dcd2596e69"
SOURCE = "00540ccf2ac2f3bf5d62b0dc2f91f6200246efff"
TREE = "3bc62842482f5b423cdb3aaca51436f397e8e428"
PREFIX = "release-inputs/v2.8.13/"
FULL = "VF_Infra_V2.8.13_FULL.zip"
UPDATE = "VF_Infra_V2.8.13_UPDATE.zip"
FILES = {
    FULL: (624960, "597f2f90b17ad4f135540873dc535f206cda01e4049686724d5c8f77123c761d", "b4941af263b8454fb8f5e77cfe0211d4109ce18b"),
    UPDATE: (1341275, "1423d21030d67e4af58cb8668eb7efe23759b74c508dc5cdded3329a618ca6f4", "33ac60df87cb7bdff91bc351b8a43701db2994e8"),
}
BASE = "https://api.github.com/repos/" + PRODUCT

def need(cond, code):
    if not cond:
        raise SystemExit("A03_PUBLIC_ONECASE_DENIED:" + code)

def git(*args):
    return subprocess.check_output(["git", "-C", "private-a03", *args], text=True, stderr=subprocess.DEVNULL).strip()

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def request(path, token, method="GET", data=None, ctype=None, allow404=False):
    need(bool(token) and len(token) >= 8, "MISSING_TOKEN")
    uri = (path if path.startswith("https://") else BASE + path)
    h = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
         "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "A03-original-private-hold-onecase"}
    if ctype: h["Content-Type"] = ctype
    if isinstance(data, dict):
        data = json.dumps(data, separators=(",", ":")).encode()
        h["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(uri, headers=h, data=data, method=method), timeout=90) as r:
            raw = r.read(16*1024*1024)
            return (r.status, json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        if e.code == 404 and method == "GET" and allow404: return (404, None)
        raise SystemExit("A03_PUBLIC_ONECASE_DENIED:HTTP_" + str(e.code)) from None
    except (urllib.error.URLError, TimeoutError, ConnectionResetError):
        raise SystemExit("A03_PUBLIC_ONECASE_BLOCKED:" +
                         ("MUTATION_RESULT_UNKNOWN" if method != "GET" else "READ_NETWORK")) from None

def archive_check(raw):
    import io
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None, "ZIP_CRC")
        names = z.namelist()
        need(len(names) == len(set(names)), "ZIP_DUPLICATES")
        need(all(not name.startswith("/") and ".." not in Path(name).parts for name in names), "ZIP_PATH")
        return z

def proof():
    e = os.environ
    event = json.loads(Path(e["GITHUB_EVENT_PATH"]).read_text())
    pr = event.get("pull_request") or {}
    actor = e.get("GITHUB_ACTOR")
    need(e.get("GITHUB_REPOSITORY") == PUBLIC and actor == OWNER and
         e.get("GITHUB_TRIGGERING_ACTOR", OWNER) == OWNER, "PUBLIC_OWNER")
    need((event.get("sender") or {}).get("login") == OWNER and
         pr.get("state") == "open" and pr.get("head", {}).get("repo", {}).get("full_name") == PUBLIC and
         pr.get("head", {}).get("ref") == BRANCH and
         pr.get("base", {}).get("ref") == "main", "TRUSTED_PR")
    action = event.get("action")
    title = pr.get("title")
    need((action in ("opened", "synchronize") and title == TITLE_PROOF) or
         (action == "edited" and title == TITLE_GO and
          event.get("changes", {}).get("title", {}).get("from") == TITLE_PROOF), "OWNER_EVENT")
    need(git("rev-parse", "HEAD") == HOLD, "EXACT_HOLD_COMMIT")
    need(git("show", "-s", "--format=%P", "HEAD") == PARENT, "SINGLE_PARENT")
    need(git("diff", "--name-status", PARENT, HOLD) == "A\t" + PREFIX + UPDATE, "SINGLE_NEW_FILE")
    need(git("rev-parse", SOURCE + "^{tree}") == TREE, "ORIGINAL_SOURCE_TREE")
    need(git("show", SOURCE + ":VERSION").strip() == "2.8.13", "ORIGINAL_VERSION")
    raw = {}
    for name, (size, digest, blob) in FILES.items():
        path = Path("private-a03") / PREFIX / name
        need(path.is_file() and not path.is_symlink(), "ORIGINAL_GIT_FILE_" + name)
        data = path.read_bytes()
        need(len(data) == size and sha(data) == digest, "ORIGINAL_SHA_" + name)
        need(git("hash-object", PREFIX + name) == blob, "ORIGINAL_BLOB_" + name)
        archive_check(data)
        raw[name] = data
    import io
    with zipfile.ZipFile(io.BytesIO(raw[FULL])) as z:
        need(len(z.namelist()) == 233 and z.read("VERSION.txt").strip() == b"2.8.13", "FULL_MANIFEST")
        manifest = json.loads(z.read("release-manifest.json"))
        need(manifest.get("file_count") == 232 and
             manifest.get("release_kind") == "repository_rename_transport_maintenance", "FULL_KIND")
        need(sha(z.read(".htaccess")) == "a89484d2e321e9b1c05cfa261840578a4dcdc64e030ddd1e885fdc2ab1f30fdb", "SECURITY_FILE")
    receipt = json.loads((Path("private-a03") / PREFIX / "A03_FORMAL_PREP_RECEIPT.json").read_text())
    need(receipt["source_sha"] == SOURCE and receipt["tree_sha"] == TREE and
         receipt["full_sha256"] == FILES[FULL][1] and
         receipt["update_sha256"] == FILES[UPDATE][1] and receipt["update_modified"] is False, "RECEIPT")
    # Public publisher's original credential scope, read-only GET. Never retry any forbidden endpoint.
    writer = e.get("VF_RELEASE_WRITE_TOKEN", "")
    status, repo = request("", writer)
    need(status == 200 and repo.get("private") is True and
         repo.get("permissions", {}).get("push") is True, "EXISTING_A03_WRITE_SCOPE")
    _, predecessor = request("/releases/tags/v2.8.12", writer)
    need(predecessor.get("tag_name") == "v2.8.12" and not predecessor.get("draft"), "PREVIOUS_RELEASE")
    _, tag = request("/git/ref/tags/v2.8.13", writer, allow404=True)
    need(tag is None or (tag.get("object") or {}).get("sha") == SOURCE, "TAG_CONFLICT")
    _, rel = request("/releases/tags/v2.8.13", writer, allow404=True)
    need(rel is None or (rel.get("tag_name") == "v2.8.13" and
         rel.get("draft") is False and rel.get("prerelease") is False), "RELEASE_CONFLICT")
    print("A03_PUBLIC_PRIVATE_GIT_HOLD_SOURCE_TREE_2ZIP_BLOB_SHA=PASS", flush=True)
    print("A03_PUBLIC_EXISTING_REPOSITORY_RELEASE_WRITE_SCOPE=PASS_NON_MUTATING", flush=True)
    return raw

def download_asset(assetid, token):
    req = urllib.request.Request(BASE + "/releases/assets/" + str(assetid),
        headers={"Authorization": "Bearer " + token, "Accept": "application/octet-stream",
                 "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "A03-original-private-hold-onecase"})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, url): return None
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=30)
        raise SystemExit("A03_PUBLIC_ONECASE_DENIED:DOWNLOAD_NOT_REDIRECT")
    except urllib.error.HTTPError as exc:
        need(exc.code in (301,302,303,307,308), "DOWNLOAD_REDIRECT")
        uri = exc.headers.get("Location") or ""
    parsed = urllib.parse.urlparse(uri)
    need(parsed.scheme == "https" and parsed.hostname in
         ("release-assets.githubusercontent.com", "objects.githubusercontent.com",
          "github-releases.githubusercontent.com"), "DOWNLOAD_HOST")
    with urllib.request.urlopen(urllib.request.Request(uri, headers={"User-Agent":"A03-private-release"}),timeout=180) as r:
        return r.read(16*1024*1024)

def publish(raw):
    e = os.environ
    need(json.loads(Path(e["GITHUB_EVENT_PATH"]).read_text())["action"] == "edited", "NO_FORMAL_GO")
    token = e["VF_RELEASE_WRITE_TOKEN"]
    note = (Path("private-a03") / PREFIX / "FORMAL_RELEASE_NOTES.md").read_bytes()
    sums = "".join(FILES[n][1] + "  " + n + "\n" for n in (FULL, UPDATE)).encode()
    provenance = json.dumps({
        "product": PRODUCT, "version": "2.8.13", "source_sha": SOURCE,
        "tree_sha": TREE, "hold_commit": HOLD, "previous_version": "2.8.12",
        "full_sha256": FILES[FULL][1], "update_sha256": FILES[UPDATE][1],
        "frozen": True, "rebuild": False, "production": False, "migration": False
    },sort_keys=True,indent=2).encode() + b"\n"
    assets = {FULL:raw[FULL],UPDATE:raw[UPDATE],"SHA256SUMS":sums,"RELEASE_PROVENANCE.json":provenance}
    _, tag = request("/git/ref/tags/v2.8.13", token, allow404=True)
    if tag is None:
        _, tag = request("/git/refs", token, method="POST",
                         data={"ref":"refs/tags/v2.8.13","sha":SOURCE})
    need((tag.get("object") or {}).get("sha") == SOURCE, "PUBLISHED_TAG")
    _, release = request("/releases/tags/v2.8.13", token, allow404=True)
    if release is None:
        _, release = request("/releases",token,method="POST",data={
            "tag_name":"v2.8.13","target_commitish":SOURCE,"name":"VF Infra v2.8.13",
            "body":note.decode(),"draft":False,"prerelease":False,
            "generate_release_notes":False})
    rid = release.get("id")
    need(isinstance(rid,int) and release.get("tag_name") == "v2.8.13" and
         release.get("draft") is False and release.get("prerelease") is False, "PUBLISHED_RELEASE")
    _, release = request("/releases/"+str(rid), token)
    present = {a["name"]:a for a in release.get("assets",[])}
    need(set(present).issubset(set(assets)), "FOREIGN_RELEASE_ASSET")
    for name, data in assets.items():
        if name not in present:
            uri = ("https://uploads.github.com/repos/"+PRODUCT+"/releases/"+str(rid)+
                   "/assets?"+urllib.parse.urlencode({"name":name}))
            _, present[name] = request(uri,token,method="POST",data=data,
                ctype="application/zip" if name.endswith(".zip") else "application/octet-stream")
        need(present[name].get("state") == "uploaded" and
             present[name].get("size") == len(data), "ASSET_SIZE_"+name)
    _, release = request("/releases/"+str(rid),token)
    actual = {a["name"]:a for a in release.get("assets",[])}
    need(set(actual) == set(assets), "ASSET_SET")
    for name, data in assets.items():
        item = actual[name]
        need(item.get("digest") == "sha256:"+sha(data), "ASSET_DIGEST_"+name)
        remote = download_asset(item["id"],token)
        need(len(remote)==len(data) and sha(remote)==sha(data), "REMOTE_REAL_BYTES_"+name)
    _, remote_tag = request("/git/ref/tags/v2.8.13",token)
    need(remote_tag["object"]["sha"]==SOURCE, "REMOTE_TAG")
    print("A03_V2813_OFFICIAL_PRIVATE_FORMAL_RELEASE_REMOTE_BYTES_SHA256=PASS",flush=True)
    print("A03_V2813_RELEASE_ID="+str(rid),flush=True)
    for name,item in actual.items():
        print("A03_ASSET_ID="+str(item["id"])+" "+name+" SHA256="+sha(assets[name]),flush=True)

if __name__=="__main__":
    need(len(sys.argv)==2 and sys.argv[1] in ("preissue","release"), "MODE")
    original = proof()
    if sys.argv[1] == "release": publish(original)
