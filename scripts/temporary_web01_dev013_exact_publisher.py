"""Owner-approved Dev-only one-time publisher, no build or Provider capability."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(".fixed-v4").resolve()))
from scripts.pages_contract import web01_site_binding,verified_repository
from scripts.pages_release_admission import checked_site,verify_web01_original_sidecars,verify_release
REPO="llhzx2018/site-web"
SOURCE="53f07306af186ea2a12b2e6871012c0b2639257e"
TREE="6021120f2f9b932ea37f73e9a2a86e7bf9d11b9c"
HOLD="693de70306b5688a97647753227771400331424a"
HOLD_TREE="f27a27975aa1ba82ada1da330e3209055f0754f6"
TAG="dev-v0.1.3"
BASE="repos/"+REPO
ORIG=Path(".private-web01-hold/WEB01_DEV_013_ORIGINALS").resolve()
TMP=Path(os.environ["RUNNER_TEMP"])/"web01-dev013-publisher"
NAMES={"vf-dev-site-dev-v0.1.3.zip":(1352925,"d2300bac0cee9233808fb22aabcc37b68e24f1995b556e0bc820f2777fd3a409"),"site-manifest.json":(24777,"6336b7f794a568c763b41bf6a366559557b7e924f33b3435831763c77ceb9080"),"RELEASE_PROVENANCE.json":(617,"10f12e2c3e3c9b1cfbbe380ecd0a7b72283ab5cc2f342665abd1a2aaf596e35d"),"SHA256SUMS":(268,"ef95594d2ccd864e037ba7784150cd036f5bf2d14c55e912af4d16888d272757")}
ZIP="vf-dev-site-dev-v0.1.3.zip"
def req(ok,code):
    if not ok: raise ValueError(code)
def cmd(args):
    p=subprocess.run(args,capture_output=True,timeout=120)
    if p.returncode: raise ValueError("COMMAND_FAILED_"+str(p.returncode))
    return p.stdout
def api(path,method="GET",data=None,missing=False):
    args=["gh","api",path,"-X",method]
    p=subprocess.run(args+(["--input","-"] if data is not None else []),input=json.dumps(data).encode() if data is not None else None,capture_output=True,timeout=120)
    if p.returncode:
        if missing and b"HTTP 404" in p.stderr: return None
        import re
        m=re.search(rb"HTTP ([0-9]{3})",p.stderr)
        raise ValueError("API_HTTP_"+(m[1].decode() if m else "UNKNOWN"))
    return json.loads(p.stdout)
def sha(b):return hashlib.sha256(b).hexdigest()
def identities():
    repo=api(BASE)
    verified_repository("W01_DEV",repo)
    req(repo["private"] is True and repo["default_branch"]=="main","PRIVATE_REPO")
    commit=api(BASE+"/git/commits/"+SOURCE)
    pr=api(BASE+"/pulls/44")
    req(commit["sha"]==SOURCE and commit["tree"]["sha"]==TREE,"SOURCE_TREE")
    req(pr["merged"] is True and pr["merge_commit_sha"]==SOURCE and pr["base"]["repo"]["id"]==1482052934 and pr["base"]["ref"]=="main","MERGED_PR")
    return repo,commit,pr
def q(rel="1",asset="2"):
    return {**web01_site_binding("W01_DEV","0.1.3"),"target":"W01_DEV","version":"0.1.3","source":SOURCE,"tree":TREE,"release":str(rel),"asset":str(asset),"pr":"44","bytes":"1352925","sha256":NAMES[ZIP][1]}
def original():
    def git(*a):return cmd(["git","-C",".private-web01-hold",*a]).decode().strip()
    req(git("rev-parse","HEAD")==HOLD and git("rev-parse","HEAD^{tree}")==HOLD_TREE,"HOLD")
    req(git("show","-s","--format=%P","HEAD")==SOURCE,"HOLD_PARENT")
    req({p.name for p in ORIG.iterdir()}==set(NAMES),"HOLD_INVENTORY")
    for n,(size,h) in NAMES.items():
        p=ORIG/n
        req(p.is_file() and not p.is_symlink() and p.stat().st_size==size and sha(p.read_bytes())==h,"ORIGINAL_BYTES")
    files=checked_site(q(),ORIG/ZIP)
    req(len(files)==155,"FILES")
    verify_web01_original_sidecars(q(),files,ORIG)
def before():
    identities()
    original()
    req(api(BASE+"/git/ref/tags/"+TAG,missing=True) is None,"TAG_ALREADY_EXISTS")
    req(api(BASE+"/releases/tags/"+TAG,missing=True) is None,"RELEASE_ALREADY_EXISTS")
    TMP.mkdir(mode=0o700,parents=True,exist_ok=True)
    marker=TMP/"admitted.json"
    marker.write_text(json.dumps({"source":SOURCE,"tree":TREE,"hold":HOLD,"hold_tree":HOLD_TREE,"run":os.environ["GITHUB_RUN_ID"],"pr":44,"originals":NAMES},sort_keys=True))
    marker.chmod(0o600)
    print("DEV013_EXACT_ORIGINAL_AND_PREWRITE=PASS")
def issue():
    # PR metadata was checked with the dedicated read-only credential in the immediately preceding step.
    # The existing Publisher token has no Pull requests read permission. Never repeat that denied GET.
    original()
    marker=TMP/"admitted.json"
    expected={"source":SOURCE,"tree":TREE,"hold":HOLD,"hold_tree":HOLD_TREE,"run":os.environ["GITHUB_RUN_ID"],"pr":44,"originals":{k:list(v) for k,v in NAMES.items()}}
    req(marker.is_file() and not marker.is_symlink() and json.loads(marker.read_text())==expected,"READ_ONLY_PR_ADMISSION_REQUIRED")
    repo=api(BASE)
    verified_repository("W01_DEV",repo)
    req(repo["private"] is True and repo.get("permissions",{}).get("push") is True,"PUBLISHER_SCOPE")
    req(api(BASE+"/git/ref/tags/"+TAG,missing=True) is None,"TAG_ALREADY_EXISTS")
    req(api(BASE+"/releases/tags/"+TAG,missing=True) is None,"RELEASE_ALREADY_EXISTS")
    print("DEV013_PUBLISHER_ADMITTED_NO_PR_READ=PASS")
    # Set exact target while the tag does not yet exist; do not allow the default branch fallback.
    print("DEV013_PUBLISHER_STEP=CREATE_EXACT_DRAFT")
    rel=api(BASE+"/releases","POST",{"tag_name":TAG,"target_commitish":SOURCE,"name":"VF Dev v0.1.3","body":"Owner-approved Private static original; Source "+SOURCE+" Tree "+TREE+". No production or hourly authorization.","draft":True,"prerelease":False,"make_latest":"false"})
    req(rel["tag_name"]==TAG and rel["target_commitish"]==SOURCE and rel["draft"] is True,"DRAFT_IDENTITY")
    print("DEV013_DRAFT_ID="+str(rel["id"]))
    print("DEV013_PUBLISHER_STEP=EXACT_LIGHTWEIGHT_TAG")
    tag=api(BASE+"/git/ref/tags/"+TAG,missing=True)
    if tag is None:
        tag=api(BASE+"/git/refs","POST",{"ref":"refs/tags/"+TAG,"sha":SOURCE})
    req(tag["ref"]=="refs/tags/"+TAG and tag["object"]["sha"]==SOURCE and tag["object"]["type"]=="commit","TAG_CREATE")
    print("DEV013_TAG_CREATED="+SOURCE)
    # Upload by exact release ID, never clobber or address another release.
    for n in sorted(NAMES):
        p=ORIG/n
        print("DEV013_PUBLISHER_STEP=UPLOAD_"+n)
        from urllib.request import Request,build_opener,HTTPRedirectHandler
        from urllib.error import HTTPError
        from urllib.parse import quote
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs): return None
        url="https://uploads.github.com/repos/"+REPO+"/releases/"+str(rel["id"])+"/assets?name="+quote(n,safe="")
        req_upload=Request(url,data=p.read_bytes(),method="POST",headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Accept":"application/vnd.github+json","Content-Type":"application/octet-stream","X-GitHub-Api-Version":"2022-11-28"})
        try:
            with build_opener(NoRedirect()).open(req_upload,timeout=120) as response:
                obj=json.load(response)
        except HTTPError as error:
            raise ValueError("UPLOAD_HTTP_"+str(error.code)) from None
        req(obj["name"]==n and obj["state"]=="uploaded" and obj["size"]==NAMES[n][0] and obj["digest"]=="sha256:"+NAMES[n][1],"UPLOAD_RECEIPT")
        print("DEV013_UPLOADED="+n+";ID="+str(obj["id"]))
    draft=api(BASE+"/releases/"+str(rel["id"]))
    req(draft["draft"] is True and draft["target_commitish"]==SOURCE and {a["name"] for a in draft["assets"]}==set(NAMES) and len(draft["assets"])==4,"DRAFT_ASSETS")
    print("DEV013_PUBLISHER_STEP=PUBLISH_EXACT_DRAFT")
    final=api(BASE+"/releases/"+str(rel["id"]),"PATCH",{"draft":False,"make_latest":"false","target_commitish":SOURCE})
    req(final["draft"] is False and final["target_commitish"]==SOURCE,"PUBLISHED_IDENTITY")
    print("DEV013_RELEASE_CREATED="+str(final["id"]))
def readback():
    repo,commit,pr=identities()
    original()
    tag=api(BASE+"/git/ref/tags/"+TAG)
    rel=api(BASE+"/releases/tags/"+TAG)
    assets={a["name"]:a for a in rel["assets"]}
    req(set(assets)==set(NAMES) and len(rel["assets"])==4,"REMOTE_INVENTORY")
    folder=TMP/"remote"
    folder.mkdir(mode=0o700,parents=True)
    for n,a in assets.items():
        b=cmd(["gh","api",BASE+"/releases/assets/"+str(a["id"]),"-H","Accept: application/octet-stream"])
        req(b==(ORIG/n).read_bytes() and len(b)==NAMES[n][0] and sha(b)==NAMES[n][1] and a["size"]==len(b) and a["digest"]=="sha256:"+sha(b) and a["state"]=="uploaded","REMOTE_BYTES")
        (folder/n).write_bytes(b)
        print("DEV013_REMOTE_ASSET="+n+";ID="+str(a["id"])+";BYTES="+str(len(b))+";SHA256="+sha(b))
    query=q(rel["id"],assets[ZIP]["id"])
    req(verify_release(query,repo,tag,commit,rel,pr)==ZIP,"V4_RELEASE")
    files=checked_site(query,folder/ZIP)
    receipt=verify_web01_original_sidecars(query,files,folder)
    req(receipt["source"]==SOURCE and len(files)==155,"V4_RECEIPT")
    print("DEV013_OFFICIAL_FIXED_V4_ADMISSION=PASS;RELEASE="+str(rel["id"])+";ASSET="+str(assets[ZIP]["id"]))
if __name__=="__main__":
    try:
        {"verify":before,"issue":issue,"readback":readback}[sys.argv[1]]()
    except Exception as e:
        print("DEV013_STOP="+(str(e)[:100] if isinstance(e,ValueError) else type(e).__name__))
        sys.exit(1)
