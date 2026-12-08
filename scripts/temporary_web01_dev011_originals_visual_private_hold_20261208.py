#!/usr/bin/env python3
"""One-time WEB01 Dev v0.1.1 exact-source ORIGINAL ZIP + actual-portal visual
Private Git retention; never uploads private material to the public repository.

Execute ONLY in the reviewed Public Runner step AFTER source byte proof, known
SHA256 and genuine browser; inject VF_RELEASE_WRITE_TOKEN into THIS step only.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import urllib.error
import urllib.request
import zipfile

REPO="llhzx2018/site-web"
SOURCE="f4ddf77cfc1a29409904c83f988ccf5ce73fcb82"
TREE="b590581d6d60c87b17f28d160c31dce4116b38e2"
EXPECTED_ZIP_SHA256="347ebbcfef494ccd07d96789a7e0a53f7fc55530d53864511c1051834e2a5e61"
EXPECTED_ZIP_BYTES=827933
TAG="dev-v0.1.1"
REF="refs/heads/web01-dev-011-originals-visual-hold-20261208"
BASE="https://api.github.com/repos/"+REPO+"/"
ROOT=Path(os.environ["RUNNER_TEMP"])/"dev011"
FORMAL=ROOT/"formal"
VISUAL=ROOT/"visuals"
ZIP="vf-dev-site-dev-v0.1.1.zip"
FOUR=(ZIP,"site-manifest.json","RELEASE_PROVENANCE.json","SHA256SUMS")
VIEWS=("home","design","web","wordpress")
WIDTHS=(390,768,1440)
SHOTS=tuple("dev-portal-"+area+"-"+str(width)+".png"
            for width in WIDTHS for area in VIEWS)
PRIVATE_ROOT="WEB01_DEV_011_ORIGINALS"
SHA40=re.compile(r"[0-9a-f]{40}\Z")

def need(condition,reason):
    if not condition:raise ValueError(reason)
def sha(data):return hashlib.sha256(data).hexdigest()

def request(method,path,payload=None,missing=False):
    need(path.startswith("git/"),"HOLD_UNREVIEWED_API")
    req_data=(json.dumps(payload,separators=(",",":")).encode("utf-8")
              if payload is not None else None)
    headers={"Accept":"application/vnd.github+json",
             "Authorization":"Bearer "+os.environ["VF_RELEASE_WRITE_TOKEN"],
             "X-GitHub-Api-Version":"2022-11-28",
             "User-Agent":"WEB01-Dev011-Originals-Visual-Private-Hold"}
    if req_data is not None:headers["Content-Type"]="application/json"
    req=urllib.request.Request(BASE+path,data=req_data,headers=headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=55) as resp:
            need(resp.status in (200,201),"HOLD_GITHUB_STATUS")
            return json.loads(resp.read(3_000_000))
    except urllib.error.HTTPError as exc:
        if missing and exc.code==404:return None
        raise ValueError("HOLD_GITHUB_HTTP_"+str(exc.code)) from None

def original_files():
    need(FORMAL.is_dir() and VISUAL.is_dir(),"HOLD_SOURCE_INPUT_MISSING")
    need({p.name for p in FORMAL.iterdir()}==set(FOUR),"HOLD_FORMAL_ORIGINAL_SET")
    original={}
    for name in FOUR:
        f=FORMAL/name
        need(f.is_file() and not f.is_symlink(),"HOLD_ORIGINAL_FILE_TYPE")
        original[name]=f.read_bytes()
    provenance=json.loads(original["RELEASE_PROVENANCE.json"])
    manifest=json.loads(original["site-manifest.json"])
    need(provenance["site_id"]=="dev" and provenance["tag"]==TAG
         and provenance["version"]=="0.1.1"
         and provenance["source"]==SOURCE and provenance["tree"]==TREE
         and provenance["status"]=="formal-eligible-not-issued"
         and provenance["release_id"] is None and provenance["asset_id"] is None,
         "HOLD_FORMAL_PROVENANCE_IDENTITY")
    need(manifest["file_count"]==149
         and manifest["sha256"]==EXPECTED_ZIP_SHA256
         and manifest["bytes"]==EXPECTED_ZIP_BYTES
         and len(original[ZIP])==EXPECTED_ZIP_BYTES
         and sha(original[ZIP])==EXPECTED_ZIP_SHA256,"HOLD_ORIGINAL_ZIP_BYTES")
    with zipfile.ZipFile(FORMAL/ZIP) as archive:
        need(archive.testzip() is None and
             len(archive.infolist())==149,"HOLD_ZIP_FILE_COUNT")
        for info in archive.infolist():
            need(not info.is_dir() and
                 ".." not in info.filename.split("/") and
                 not info.filename.startswith("/") and
                 manifest["files"][info.filename]=={
                   "bytes":info.file_size,"sha256":sha(archive.read(info.filename))},
                 "HOLD_ZIP_FILE_IDENTITY")
        identity=json.loads(archive.read("release.json"))
        need(identity["site_id"]=="dev" and identity["version"]=="0.1.1"
             and identity["status"]=="formal-eligible",
             "HOLD_PUBLIC_RELEASE_VERSION")
    need(set(original["SHA256SUMS"].decode("utf-8").splitlines())==
         {sha(original[name])+"  "+name for name in FOUR[:-1]},
         "HOLD_ORIGINAL_SIDECAR_SUMS")
    return original

def visual_files():
    need({p.name for p in VISUAL.iterdir()}==set(SHOTS),"HOLD_REVIEWED_VISUAL_SET")
    assets={}
    inventory=[]
    for name in SHOTS:
        file=VISUAL/name
        need(file.is_file() and not file.is_symlink(),"HOLD_VISUAL_FILE_TYPE")
        raw=file.read_bytes()
        need(1024<len(raw)<8_000_000 and
             raw.startswith(b"\x89PNG\r\n\x1a\n") and raw[12:16]==b"IHDR",
             "HOLD_VISUAL_NOT_A_REAL_PNG")
        width,height=struct.unpack_from(">II",raw,16)
        expected_width=int(name.rsplit("-",1)[1].split(".")[0])
        need(width==expected_width and height>=700 and height<=32000,
             "HOLD_VISUAL_VIEWPORT")
        assets[name]=raw
        inventory.append({"filename":name,"bytes":len(raw),"sha256":sha(raw),
                          "width":width,"height":height})
    record={
       "schema":"vf.web.dev011.actual-portal-visual/1",
       "source":SOURCE,"tree":TREE,"tag":TAG,
       "site_zip_sha256":EXPECTED_ZIP_SHA256,
       "status":"formal-eligible-not-issued; not production",
       "screenshot_scope":"Actual static VF Dev candidate viewport screenshots taken from exact ZIP unpacking. NOT DEV02 Laravel runtime or DEV03 WordPress runtime screenshots.",
       "screenshot_publication":"PRIVATE REVIEW ONLY; no public embedding or authenticated binary proxy",
       "viewports":list(WIDTHS),"views":list(VIEWS),"screenshots":inventory}
    assets["VISUAL_INDEX.json"]=(json.dumps(record,ensure_ascii=False,sort_keys=True,
                                             indent=2)+"\n").encode()
    return assets

def main():
    originals=original_files()
    visuals=visual_files()
    contents={**originals,**visuals}
    source=request("GET","git/commits/"+SOURCE)
    need(source["sha"]==SOURCE and source["tree"]["sha"]==TREE,"HOLD_SOURCE_TREE")
    existing=request("GET","git/ref/heads/"+REF.rsplit("/",1)[-1],missing=True)
    if existing is not None:
        commit=request("GET","git/commits/"+existing["object"]["sha"])
        need(len(commit["parents"])==1 and
             commit["parents"][0]["sha"]==SOURCE,"HOLD_REUSED_PARENT")
        tree=request("GET","git/trees/"+commit["tree"]["sha"]+"?recursive=1")
        files={x["path"]:x for x in tree["tree"] if
               x["path"].startswith(PRIVATE_ROOT+"/")}
        need(set(files)=={PRIVATE_ROOT+"/"+n for n in contents},"HOLD_REUSED_FILE_SET")
        for name,raw in contents.items():
            item=request("GET","git/blobs/"+files[PRIVATE_ROOT+"/"+name]["sha"])
            need(base64.b64decode(item["content"])==raw,"HOLD_REUSED_ORIGINAL_BYTES")
        print("WEB01_DEV011_PRIVATE_HOLD_REMOTE=PASS;REUSED=YES;COMMIT="+
              existing["object"]["sha"]+";ZIP_BYTES="+str(EXPECTED_ZIP_BYTES)+
              ";ZIP_SHA256="+EXPECTED_ZIP_SHA256+";VISUALS="+str(len(SHOTS)))
        return
    blobs={}
    for name,raw in contents.items():
        blob=request("POST","git/blobs",
             {"content":base64.b64encode(raw).decode("ascii"),"encoding":"base64"})
        need(SHA40.fullmatch(blob["sha"]) is not None,"HOLD_BINARY_BLOB_SHA")
        blobs[name]=blob["sha"]
    items=[{"path":PRIVATE_ROOT+"/"+name,"mode":"100644",
            "type":"blob","sha":blobs[name]} for name in sorted(contents)]
    tree=request("POST","git/trees",{"base_tree":TREE,"tree":items})
    need(SHA40.fullmatch(tree["sha"]) is not None,"HOLD_TREE_IDENTITY")
    commit=request("POST","git/commits",
          {"message":"hold(web01): original Dev 0.1.1 149-file site and 12 actual private portal screenshots; NOT RELEASE",
           "tree":tree["sha"],"parents":[SOURCE]})
    need(SHA40.fullmatch(commit["sha"]) is not None,"HOLD_COMMIT_IDENTITY")
    newref=request("POST","git/refs",{"ref":REF,"sha":commit["sha"]})
    need(newref["ref"]==REF and newref["object"]["sha"]==commit["sha"],
         "HOLD_REF_IDENTITY")
    persisted=request("GET","git/commits/"+commit["sha"])
    need(persisted["tree"]["sha"]==tree["sha"] and
         len(persisted["parents"])==1 and persisted["parents"][0]["sha"]==SOURCE,
         "HOLD_PARENT_TREE_READBACK")
    remote=request("GET","git/trees/"+tree["sha"]+"?recursive=1")
    refs={e["path"]:e for e in remote["tree"] if e["path"].startswith(PRIVATE_ROOT+"/")}
    need(set(refs)=={PRIVATE_ROOT+"/"+n for n in contents},"HOLD_REMOTE_PATH_SET")
    for name,raw in contents.items():
        need(refs[PRIVATE_ROOT+"/"+name]["sha"]==blobs[name],"HOLD_REMOTE_TREE_BLOB")
        item=request("GET","git/blobs/"+blobs[name])
        need(base64.b64decode(item["content"])==raw,"HOLD_REMOTE_RAW_BYTES")
    print("WEB01_DEV011_PRIVATE_HOLD_REMOTE=PASS;REUSED=NO;COMMIT="+commit["sha"]+
          ";TREE="+tree["sha"]+";ZIP_BYTES="+str(EXPECTED_ZIP_BYTES)+
          ";ZIP_SHA256="+EXPECTED_ZIP_SHA256+";VISUALS="+str(len(SHOTS))+
          ";ORIGINAL_ASSETS=4;PRODUCTION=NO;RELEASE_ISSUED=NO")

if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,OSError,TypeError,RuntimeError,zipfile.BadZipFile) as exc:
        error=str(exc)
        print("WEB01_DEV011_PRIVATE_HOLD_STOP="+error if
              re.fullmatch(r"[A-Z_0-9]+",error) else
              "WEB01_DEV011_PRIVATE_HOLD_STOP=ERROR",file=sys.stderr)
        sys.exit(1)
