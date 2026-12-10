#!/usr/bin/env python3
"""WEB01 0.6.3 one-time immutable Private candidate retention, not a Release.

Only audited compiled-only formal-original files enter the existing private
owning repository. No Public Artifact, provider, workflow, credential or
production mutation. Only run after exact-source unit + real-GOV + ZIP browser.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError

REPO = "llhzx2018/site-web"
SOURCE = "eb46eec1b614ed50b5be0afba907146e329e0563"
SOURCE_TREE = "fb68234b9b37642d416e86d9acdb41174ce80cc5"
TAG = "app-v0.6.3"
REF = "refs/heads/web01-app-063-original-candidate-hold-20261210"
BASE = "https://api.github.com/repos/" + REPO + "/"
FILES = ("vf-app-site-app-v0.6.3.zip", "site-manifest.json",
         "RELEASE_PROVENANCE.json", "SHA256SUMS")
ROOT = Path(os.environ["RUNNER_TEMP"]) / "app063" / "formal"

def require(condition, label):
    if not condition:
        raise ValueError(label)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def call(method, path, data=None, missing=False):
    allowed_get = path=="" or path.startswith(("git/commits/","git/trees/","git/blobs/","git/ref/heads/"))
    require((method=="GET" and allowed_get) or (method=="POST" and path in ("git/blobs","git/trees","git/commits","git/refs")), "PRIVATE_TARGET_PATH")
    headers = {"Accept":"application/vnd.github+json",
               "Authorization":"Bearer " + os.environ["VF_RELEASE_WRITE_TOKEN"],
               "User-Agent":"VF-WEB01-private-candidate-retention",
               "X-GitHub-Api-Version":"2022-11-28"}
    payload=None
    if data is not None:
        payload=json.dumps(data, separators=(",", ":")).encode()
        headers["Content-Type"]="application/json"
    # GitHub's documented repository metadata endpoint has no trailing slash.
    url=BASE.rstrip("/") if path=="" else BASE+path
    request=Request(url, data=payload, method=method, headers=headers)
    try:
        with urlopen(request,timeout=35) as stream:
            require(stream.status in (200,201), "PRIVATE_API_STATUS")
            return json.loads(stream.read(2_000_000))
    except HTTPError as e:
        if missing and e.code==404:return None
        scope="REPO" if not path else path.split("/")[1].upper()
        raise ValueError("PRIVATE_API_HTTP_"+str(e.code)+"_"+method+"_"+scope) from None

def tree_entries(sha):
    row=call("GET","git/trees/"+sha+"?recursive=1")
    require(row.get("truncated") is False and isinstance(row.get("tree"),list),"PRIVATE_TREE_COMPLETE")
    items=[e for e in row["tree"] if e.get("type")!="tree"]
    require(len({e["path"] for e in items})==len(items),"PRIVATE_TREE_UNIQUE")
    return {e["path"]:{k:e[k] for k in ("sha","mode","type")} for e in items}

def verify_hold(commit_sha,contents):
    commit=call("GET","git/commits/"+commit_sha)
    require(len(commit["parents"])==1 and commit["parents"][0]["sha"]==SOURCE,"PRIVATE_HOLD_PARENT")
    original=tree_entries(SOURCE_TREE)
    actual=tree_entries(commit["tree"]["sha"])
    expected={"WEB01_APP_063_ORIGINALS/"+p for p in FILES}
    require(not set(original)&expected and set(actual)==set(original)|expected and
            all(actual[k]==v for k,v in original.items()),"PRIVATE_HOLD_ONLY_ORIGINALS")
    for name in FILES:
        item=actual["WEB01_APP_063_ORIGINALS/"+name]
        require(item["type"]=="blob" and item["mode"]=="100644","PRIVATE_HOLD_FILE_TYPE")
        obj=call("GET","git/blobs/"+item["sha"])
        require(obj.get("encoding")=="base64" and base64.b64decode(obj["content"])==contents[name],
                "PRIVATE_REMOTE_ORIGINAL_BYTES")
    print("WEB01_APP063_PRIVATE_HOLD_REMOTE=PASS;COMMIT="+commit_sha+
          ";TREE="+commit["tree"]["sha"]+";ZIP_BYTES="+str(len(contents[FILES[0]]))+
          ";ZIP_SHA256="+sha(contents[FILES[0]])+";FILES=4;RELEASE_ISSUED=NO")

def preflight():
    repo=call("GET","")
    require(repo.get("id")==1482052934 and repo.get("private") is True and repo.get("full_name")==REPO,
            "PRIVATE_REPOSITORY_ID")
    source=call("GET","git/commits/"+SOURCE)
    require(source.get("sha")==SOURCE and source["tree"]["sha"]==SOURCE_TREE,"PRIVATE_SOURCE_TREE")
    print("APP063_EXISTING_PRIVATE_HOLD_READ_PREFLIGHT=PASS;WRITE=NO")

def main():
    preflight()
    require(ROOT.is_dir() and not ROOT.is_symlink(), "PRIVATE_ORIGINAL_ROOT")
    contents={p:(ROOT/p).read_bytes() for p in FILES}
    require({x.name for x in ROOT.iterdir()}==set(FILES), "PRIVATE_FOUR_ASSETS")
    for p in FILES:
        require((ROOT/p).is_file() and not (ROOT/p).is_symlink(), "PRIVATE_ASSET_SYMLINK")
    manifest=json.loads(contents["site-manifest.json"])
    provenance=json.loads(contents["RELEASE_PROVENANCE.json"])
    require(manifest["site_id"]=="app" and manifest["version"]=="0.6.3"
            and manifest["file_count"]==17 and manifest["bytes"]==len(contents[FILES[0]])
            and manifest["sha256"]==sha(contents[FILES[0]]) and
            provenance["tag"]==TAG and provenance["status"]=="formal-eligible-not-issued" and
            provenance["source"]==SOURCE and provenance["tree"]==SOURCE_TREE and
            provenance["release_id"] is None and provenance["asset_id"] is None,
            "PRIVATE_FORMAL_SOURCE_PROVENANCE")
    sums=contents["SHA256SUMS"].decode().splitlines()
    require(set(sums)=={sha(contents[p])+"  "+p for p in FILES[:-1]}, "PRIVATE_SIDECAR_SUMS")
    source=call("GET","git/commits/"+SOURCE)
    require(source.get("sha")==SOURCE and source["tree"]["sha"]==SOURCE_TREE,
            "PRIVATE_SOURCE_TREE")
    existing=call("GET","git/ref/heads/"+REF.split("/")[-1],missing=True)
    if existing is not None:
        verify_hold(existing["object"]["sha"],contents)
        return
    blobs={}
    for name in FILES:
        obj=call("POST","git/blobs",{"content":base64.b64encode(contents[name]).decode(),
                                    "encoding":"base64"})
        blobs[name]=obj["sha"]
        require(re.fullmatch(r"[a-f0-9]{40}",blobs[name]) is not None,"PRIVATE_BLOB_SHA")
    entries=[{"path":"WEB01_APP_063_ORIGINALS/"+name,
              "mode":"100644","type":"blob","sha":blobs[name]} for name in FILES]
    tree=call("POST","git/trees",{"base_tree":SOURCE_TREE,"tree":entries})
    require(re.fullmatch(r"[a-f0-9]{40}",tree["sha"]) is not None,"PRIVATE_TREE_SHA")
    commit=call("POST","git/commits",
                {"message":"hold(web01): v0.6.3 exact real-GOV formal-eligible originals; NOT RELEASE",
                 "tree":tree["sha"],"parents":[SOURCE]})
    require(re.fullmatch(r"[a-f0-9]{40}",commit["sha"]) is not None,"PRIVATE_COMMIT_SHA")
    ref=call("POST","git/refs",{"ref":REF,"sha":commit["sha"]})
    require(ref["ref"]==REF and ref["object"]["sha"]==commit["sha"],"PRIVATE_HOLD_REF")
    verify_hold(commit["sha"],contents)

if __name__=="__main__":
    try:
        if sys.argv[1:]==["--preflight"]:
            preflight()
        else:
            require(not sys.argv[1:],"PRIVATE_HOLD_ARGUMENT")
            main()
    except (ValueError, KeyError, OSError, TypeError, RuntimeError) as e:
        label=str(e)
        print("WEB01_APP063_PRIVATE_HOLD_STOP="+label if re.fullmatch(r"[A-Z_0-9]+",label)
              else "WEB01_APP063_PRIVATE_HOLD_STOP=ERROR",file=sys.stderr)
        sys.exit(1)
