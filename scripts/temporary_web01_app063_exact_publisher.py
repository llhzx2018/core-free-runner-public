"""Owner-approved App-only one-time publisher, no build or Provider capability."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(".fixed-v5").resolve()))
from scripts.pages_contract import web01_site_binding,verified_repository
from scripts.pages_release_admission import checked_site,verify_web01_original_sidecars,verify_release
REPO="llhzx2018/site-web"
SOURCE="905dedf65de94977dc28707020e58dd68b6d32ab"
TREE="fb68234b9b37642d416e86d9acdb41174ce80cc5"
HOLD="ff86aca794d4aa54777135207d14fb2dd376f4ea"
HOLD_TREE="e4ad4f7d45f0b0c77c38d17763b567ef93c8bec6"
TAG="app-v0.6.3"
BASE="repos/"+REPO
ORIG=Path(".private-web01-hold/WEB01_APP_063_ORIGINALS").resolve()
TMP=Path(os.environ["RUNNER_TEMP"])/"web01-app063-publisher"
NAMES={"vf-app-site-app-v0.6.3.zip":(274825,"2cf894601d80be90bbd0f8de01bda415c282aad6c3964087ea5319484952cb45"),"site-manifest.json":(2531,"2ff72362da7a5686c46b3bdd3f9254db3faa508986faf20bc21a5fe79b4feb2c"),"RELEASE_PROVENANCE.json":(616,"319104a4dee99fa198215518d85208782c7a12075af81d767564a5a812ee93d1"),"SHA256SUMS":(268,"46374122854ce02e3c0c363825a9280aad52ca9771edb851f367827887d25e23")}
ZIP="vf-app-site-app-v0.6.3.zip"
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
    verified_repository("W01_APP",repo)
    req(repo["private"] is True and repo["default_branch"]=="main","PRIVATE_REPO")
    commit=api(BASE+"/git/commits/"+SOURCE)
    pr=api(BASE+"/pulls/52")
    req(commit["sha"]==SOURCE and commit["tree"]["sha"]==TREE,"SOURCE_TREE")
    req(pr["merged"] is True and pr["merge_commit_sha"]==SOURCE and pr["base"]["repo"]["id"]==1482052934 and pr["base"]["ref"]=="main","MERGED_PR")
    return repo,commit,pr
def q(rel="1",asset="2"):
    return {**web01_site_binding("W01_APP","0.6.3"),"target":"W01_APP","version":"0.6.3","source":SOURCE,"tree":TREE,"release":str(rel),"asset":str(asset),"pr":"52","bytes":"274825","sha256":NAMES[ZIP][1]}
def original():
    def git(*a):return cmd(["git","-C",".private-web01-hold",*a]).decode().strip()
    req(git("rev-parse","HEAD")==HOLD and git("rev-parse","HEAD^{tree}")==HOLD_TREE,"HOLD")
    req(git("show","-s","--format=%P","HEAD")==SOURCE,"HOLD_PARENT")
    req({p.name for p in ORIG.iterdir()}==set(NAMES),"HOLD_INVENTORY")
    for n,(size,h) in NAMES.items():
        p=ORIG/n
        req(p.is_file() and not p.is_symlink() and p.stat().st_size==size and sha(p.read_bytes())==h,"ORIGINAL_BYTES")
    files=checked_site(q(),ORIG/ZIP)
    req(len(files)==17,"FILES")
    verify_web01_original_sidecars(q(),files,ORIG)
def before():
    identities()
    original()
    req(api(BASE+"/git/ref/tags/"+TAG,missing=True) is None,"TAG_ALREADY_EXISTS")
    req(api(BASE+"/releases/tags/"+TAG,missing=True) is None,"RELEASE_ALREADY_EXISTS")
    TMP.mkdir(mode=0o700,parents=True,exist_ok=True)
    marker=TMP/"admitted.json"
    marker.write_text(json.dumps({"source":SOURCE,"tree":TREE,"hold":HOLD,"hold_tree":HOLD_TREE,"run":os.environ["GITHUB_RUN_ID"],"pr":52,"originals":NAMES},sort_keys=True))
    marker.chmod(0o600)
    print("APP063_EXACT_ORIGINAL_AND_PREWRITE=PASS")
def issue():
    # PR metadata was checked with the dedicated read-only credential in the immediately preceding step.
    # The existing Publisher token has no Pull requests read permission. Never repeat that denied GET.
    original()
    marker=TMP/"admitted.json"
    expected={"source":SOURCE,"tree":TREE,"hold":HOLD,"hold_tree":HOLD_TREE,"run":os.environ["GITHUB_RUN_ID"],"pr":52,"originals":{k:list(v) for k,v in NAMES.items()}}
    req(marker.is_file() and not marker.is_symlink() and json.loads(marker.read_text())==expected,"READ_ONLY_PR_ADMISSION_REQUIRED")
    repo=api(BASE)
    verified_repository("W01_APP",repo)
    req(repo["private"] is True and repo.get("permissions",{}).get("push") is True,"PUBLISHER_SCOPE")
    req(api(BASE+"/git/ref/tags/"+TAG,missing=True) is None,"TAG_ALREADY_EXISTS")
    req(api(BASE+"/releases/tags/"+TAG,missing=True) is None,"RELEASE_ALREADY_EXISTS")
    print("APP063_PUBLISHER_ADMITTED_NO_PR_READ=PASS")
    # Set exact target while the tag does not yet exist; do not allow the default branch fallback.
    print("APP063_PUBLISHER_STEP=CREATE_EXACT_DRAFT")
    rel=api(BASE+"/releases","POST",{"tag_name":TAG,"target_commitish":SOURCE,"name":"VF App v0.6.3","body":"Owner-approved Private static original; Source "+SOURCE+" Tree "+TREE+". No production or hourly authorization.","draft":True,"prerelease":False,"make_latest":"false"})
    req(rel["tag_name"]==TAG and rel["target_commitish"]==SOURCE and rel["draft"] is True,"DRAFT_IDENTITY")
    print("APP063_DRAFT_ID="+str(rel["id"]))
    print("APP063_PUBLISHER_STEP=EXACT_LIGHTWEIGHT_TAG")
    tag=api(BASE+"/git/ref/tags/"+TAG,missing=True)
    if tag is None:
        tag=api(BASE+"/git/refs","POST",{"ref":"refs/tags/"+TAG,"sha":SOURCE})
    req(tag["ref"]=="refs/tags/"+TAG and tag["object"]["sha"]==SOURCE and tag["object"]["type"]=="commit","TAG_CREATE")
    print("APP063_TAG_CREATED="+SOURCE)
    # Upload by exact release ID, never clobber or address another release.
    for n in sorted(NAMES):
        p=ORIG/n
        print("APP063_PUBLISHER_STEP=UPLOAD_"+n)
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
        print("APP063_UPLOADED="+n+";ID="+str(obj["id"]))
    draft=api(BASE+"/releases/"+str(rel["id"]))
    req(draft["draft"] is True and draft["target_commitish"]==SOURCE and {a["name"] for a in draft["assets"]}==set(NAMES) and len(draft["assets"])==4,"DRAFT_ASSETS")
    print("APP063_PUBLISHER_STEP=PUBLISH_EXACT_DRAFT")
    final=api(BASE+"/releases/"+str(rel["id"]),"PATCH",{"draft":False,"make_latest":"false","target_commitish":SOURCE})
    req(final["draft"] is False and final["target_commitish"]==SOURCE,"PUBLISHED_IDENTITY")
    print("APP063_RELEASE_CREATED="+str(final["id"]))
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
        print("APP063_REMOTE_ASSET="+n+";ID="+str(a["id"])+";BYTES="+str(len(b))+";SHA256="+sha(b))
    query=q(rel["id"],assets[ZIP]["id"])
    req(verify_release(query,repo,tag,commit,rel,pr)==ZIP,"V5_RELEASE")
    files=checked_site(query,folder/ZIP)
    receipt=verify_web01_original_sidecars(query,files,folder)
    req(receipt["source"]==SOURCE and len(files)==17,"V5_RECEIPT")
    print("APP063_OFFICIAL_FIXED_V5_ADMISSION=PASS;RELEASE="+str(rel["id"])+";ASSET="+str(assets[ZIP]["id"]))
if __name__=="__main__":
    try:
        {"verify":before,"issue":issue,"readback":readback}[sys.argv[1]]()
    except Exception as e:
        print("APP063_STOP="+(str(e)[:100] if isinstance(e,ValueError) else type(e).__name__))
        sys.exit(1)
