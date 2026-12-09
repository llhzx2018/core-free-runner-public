#!/usr/bin/env python3
"""WEB01 0.1.4 one-time immutable Private candidate retention, not a Release.

Only audited compiled-only formal-original files enter the existing private
owning repository. No Public Artifact, provider, workflow, credential or
production mutation. Only run after exact-source unit + Dev + ZIP browser.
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
SOURCE = "7949cac198b359f61fd941143fdf68f3c0cd5e56"
SOURCE_TREE = "c179ea208514d7b1c072007650834e4ed6d3bdf3"
TAG = "dev-v0.1.4"
REF = "refs/heads/web01-dev-014-five-workspaces-final-original-hold-20261209"
BASE = "https://api.github.com/repos/" + REPO + "/"
FILES = ("vf-dev-site-dev-v0.1.4.zip", "site-manifest.json",
         "RELEASE_PROVENANCE.json", "SHA256SUMS")
ROOT = Path(os.environ["RUNNER_TEMP"]) / "dev014" / "formal"

def require(condition, label):
    if not condition:
        raise ValueError(label)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def call(method, path, data=None, missing=False):
    require(path.startswith(("git/", "releases/")), "PRIVATE_TARGET_PATH")
    headers = {"Accept":"application/vnd.github+json",
               "Authorization":"Bearer " + os.environ["VF_RELEASE_WRITE_TOKEN"],
               "User-Agent":"VF-WEB01-private-candidate-retention",
               "X-GitHub-Api-Version":"2022-11-28"}
    payload=None
    if data is not None:
        payload=json.dumps(data, separators=(",", ":")).encode()
        headers["Content-Type"]="application/json"
    request=Request(BASE+path, data=payload, method=method, headers=headers)
    try:
        with urlopen(request,timeout=35) as stream:
            require(stream.status in (200,201), "PRIVATE_API_STATUS")
            return json.loads(stream.read(12_000_000))
    except HTTPError as e:
        if missing and e.code==404:return None
        raise ValueError("PRIVATE_API_HTTP_"+str(e.code)) from None

def main():
    require(ROOT.is_dir() and not ROOT.is_symlink(), "PRIVATE_ORIGINAL_ROOT")
    contents={p:(ROOT/p).read_bytes() for p in FILES}
    require({x.name for x in ROOT.iterdir()}==set(FILES), "PRIVATE_FOUR_ASSETS")
    for p in FILES:
        require((ROOT/p).is_file() and not (ROOT/p).is_symlink(), "PRIVATE_ASSET_SYMLINK")
    manifest=json.loads(contents["site-manifest.json"])
    provenance=json.loads(contents["RELEASE_PROVENANCE.json"])
    require(manifest["site_id"]=="dev" and manifest["version"]=="0.1.4"
            and 100 < manifest["file_count"] <= 500 and manifest["bytes"]==len(contents[FILES[0]])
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
        commit=call("GET","git/commits/"+existing["object"]["sha"])
        require(len(commit["parents"])==1 and commit["parents"][0]["sha"]==SOURCE,
                "PRIVATE_HOLD_PARENT")
        tree=call("GET","git/trees/"+commit["tree"]["sha"]+"?recursive=1")
        entries={e["path"]:e for e in tree["tree"]}
        require({k for k in entries if k.startswith("WEB01_DEV_014_ORIGINALS/")}=={"WEB01_DEV_014_ORIGINALS/"+p for p in FILES},"PRIVATE_HOLD_TREE")
        for name in FILES:
            obj=call("GET","git/blobs/"+entries["WEB01_DEV_014_ORIGINALS/"+name]["sha"])
            require(base64.b64decode(obj["content"])==contents[name],"PRIVATE_HOLD_REUSED_BYTES")
        print("WEB01_DEV014_PRIVATE_HOLD_REMOTE=PASS;COMMIT="+existing["object"]["sha"]+
              ";ZIP_BYTES="+str(len(contents[FILES[0]]))+";ZIP_SHA256="+sha(contents[FILES[0]]))
        return
    blobs={}
    for name in FILES:
        obj=call("POST","git/blobs",{"content":base64.b64encode(contents[name]).decode(),
                                    "encoding":"base64"})
        blobs[name]=obj["sha"]
        require(re.fullmatch(r"[a-f0-9]{40}",blobs[name]) is not None,"PRIVATE_BLOB_SHA")
    entries=[{"path":"WEB01_DEV_014_ORIGINALS/"+name,
              "mode":"100644","type":"blob","sha":blobs[name]} for name in FILES]
    tree=call("POST","git/trees",{"base_tree":SOURCE_TREE,"tree":entries})
    require(re.fullmatch(r"[a-f0-9]{40}",tree["sha"]) is not None,"PRIVATE_TREE_SHA")
    commit=call("POST","git/commits",
                {"message":"hold(web01): v0.1.4 exact Dev formal-eligible originals; NOT RELEASE",
                 "tree":tree["sha"],"parents":[SOURCE]})
    require(re.fullmatch(r"[a-f0-9]{40}",commit["sha"]) is not None,"PRIVATE_COMMIT_SHA")
    ref=call("POST","git/refs",{"ref":REF,"sha":commit["sha"]})
    require(ref["ref"]==REF and ref["object"]["sha"]==commit["sha"],"PRIVATE_HOLD_REF")
    got=call("GET","git/commits/"+commit["sha"])
    require(got["tree"]["sha"]==tree["sha"] and len(got["parents"])==1 and
            got["parents"][0]["sha"]==SOURCE,"PRIVATE_HOLD_PARENT")
    remote=call("GET","git/trees/"+tree["sha"]+"?recursive=1")
    remote_entries={x["path"]:x for x in remote["tree"]}
    for name in FILES:
        key="WEB01_DEV_014_ORIGINALS/"+name
        require(remote_entries[key]["sha"]==blobs[name],"PRIVATE_HOLD_TREE_BIND")
        obj=call("GET","git/blobs/"+blobs[name])
        require(base64.b64decode(obj["content"])==contents[name],"PRIVATE_REMOTE_ORIGINAL_BYTES")
    print("WEB01_DEV014_PRIVATE_HOLD_REMOTE=PASS;COMMIT="+commit["sha"]+
          ";TREE="+tree["sha"]+";ZIP_BYTES="+str(len(contents[FILES[0]]))+
          ";ZIP_SHA256="+sha(contents[FILES[0]])+";FILES=4;RELEASE_ISSUED=NO")


def retain_visuals():
    # A distinct private evidence branch, not a release input or a public artifact.
    folder=ROOT.parent/"visuals"
    names={f"dev014-{w}-{theme}.jpg" for w in (390,768,1440) for theme in ("light","dark")}
    require(folder.is_dir() and {p.name for p in folder.iterdir()}==names,"VISUAL_EXACT_SET")
    contents={}
    for name in sorted(names):
        p=folder/name
        require(p.is_file() and not p.is_symlink(),"VISUAL_FILE")
        data=p.read_bytes()
        require(1000<len(data)<1_000_000 and data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9"),"VISUAL_JPEG")
        contents[name]=data
    receipt=json.dumps({"source":SOURCE,"tree":SOURCE_TREE,"visuals":{name:{"bytes":len(data),"sha256":sha(data)} for name,data in contents.items()}},sort_keys=True).encode()+b"\n"
    contents["VISUAL_RECEIPT.json"]=receipt
    refname="web01-dev-014-five-workspaces-final-visual-hold-20261209"
    prefix="WEB01_DEV_014_INTERNAL_VISUALS/"
    require(call("GET","git/ref/heads/"+refname,missing=True) is None,"VISUAL_REF_EXISTS")
    blobs={}
    for name,data in contents.items():
        blobs[name]=call("POST","git/blobs",{"content":base64.b64encode(data).decode(),"encoding":"base64"})["sha"]
    tree=call("POST","git/trees",{"base_tree":SOURCE_TREE,"tree":[{"path":prefix+name,"mode":"100644","type":"blob","sha":blob} for name,blob in blobs.items()]})
    commit=call("POST","git/commits",{"message":"evidence(web01): private actual owner layout visual review","tree":tree["sha"],"parents":[SOURCE]})
    ref=call("POST","git/refs",{"ref":"refs/heads/"+refname,"sha":commit["sha"]})
    require(ref["object"]["sha"]==commit["sha"],"VISUAL_REF_BIND")
    remote=call("GET","git/trees/"+tree["sha"]+"?recursive=1")
    entries={e["path"]:e["sha"] for e in remote["tree"] if e["type"]=="blob" and e["path"].startswith(prefix)}
    require(set(entries)=={prefix+name for name in contents},"VISUAL_REMOTE_FILES")
    for name,data in contents.items():
        obj=call("GET","git/blobs/"+entries[prefix+name])
        require(base64.b64decode(obj["content"])==data,"VISUAL_REMOTE_BYTES")
    print("DEV014_PRIVATE_INTERNAL_VISUALS=PASS;COMMIT="+commit["sha"]+";TREE="+tree["sha"]+";SHEETS=6")

if __name__=="__main__":
    try:
        main()
        retain_visuals()
    except (ValueError, KeyError, OSError, TypeError, RuntimeError) as e:
        label=str(e)
        print("WEB01_DEV014_PRIVATE_HOLD_STOP="+label if re.fullmatch(r"[A-Z_0-9]+",label)
              else "WEB01_DEV014_PRIVATE_HOLD_STOP=ERROR",file=sys.stderr)
        sys.exit(1)
