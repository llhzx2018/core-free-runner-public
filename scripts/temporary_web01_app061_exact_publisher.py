"""Owner-approved App-only one-time publisher, no build or Provider capability."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(".fixed-v4").resolve()))
from scripts.pages_contract import web01_site_binding,verified_repository
from scripts.pages_release_admission import checked_site,verify_web01_original_sidecars,verify_release
REPO="llhzx2018/site-web"
SOURCE="3ec1883a8c5b7559e9dedb1078d10c56f1860ac8"
TREE="9212c9bea9c116f63c49853872b02eb252edbd07"
HOLD="b27a0577a5bfcf9a104843ddda168d8689a2f6b1"
HOLD_TREE="7b95dcb4720eaf610e1bf7365ed3f85ab36fdd6d"
TAG="app-v0.6.1"
BASE="repos/"+REPO
ORIG=Path(".private-web01-hold/WEB01_APP_061_ORIGINALS").resolve()
TMP=Path(os.environ["RUNNER_TEMP"])/"web01-app061-publisher"
NAMES={"vf-app-site-app-v0.6.1.zip":(276999,"5aac403d2534f9ba513bca31ae973d83f59be12a663347ffdd2d0ea5900b8640"),"site-manifest.json":(2530,"0c128cbfaa9c7fa4a09879a17d190fae92bbd659fa91289f3a5f6e7bc9f01491"),"RELEASE_PROVENANCE.json":(616,"3a16b8ae2e18f47090b8697224f33cab1e755deb95fe74f885de8e024b5aa792"),"SHA256SUMS":(268,"3f7d753560ea84ee5f27ea1088fc6529d143c7f568a78500258b90b2aeec55d3")}
ZIP="vf-app-site-app-v0.6.1.zip"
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
    pr=api(BASE+"/pulls/34")
    req(commit["sha"]==SOURCE and commit["tree"]["sha"]==TREE,"SOURCE_TREE")
    req(pr["merged"] is True and pr["merge_commit_sha"]==SOURCE and pr["base"]["repo"]["id"]==1482052934 and pr["base"]["ref"]=="main","MERGED_PR")
    return repo,commit,pr
def q(rel="1",asset="2"):
    return {**web01_site_binding("W01_APP","0.6.1"),"target":"W01_APP","version":"0.6.1","source":SOURCE,"tree":TREE,"release":str(rel),"asset":str(asset),"pr":"34","bytes":"276999","sha256":NAMES[ZIP][1]}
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
    print("APP061_EXACT_ORIGINAL_AND_PREWRITE=PASS")
def issue():
    before()
    tag=api(BASE+"/git/refs","POST",{"ref":"refs/tags/"+TAG,"sha":SOURCE})
    req(tag["object"]["sha"]==SOURCE and tag["object"]["type"]=="commit","TAG_CREATE")
    print("APP061_TAG_CREATED="+SOURCE)
    rel=api(BASE+"/releases","POST",{"tag_name":TAG,"target_commitish":SOURCE,"name":"VF App v0.6.1","body":"Owner-approved Private static original; Source "+SOURCE+" Tree "+TREE+". No production or hourly authorization.","draft":True,"prerelease":False,"make_latest":"false"})
    req(rel["tag_name"]==TAG and rel["target_commitish"]==SOURCE and rel["draft"] is True,"DRAFT_IDENTITY")
    print("APP061_DRAFT_ID="+str(rel["id"]))
    # Upload by exact release ID, never clobber or address another release.
    for n in sorted(NAMES):
        p=ORIG/n
        a=cmd(["gh","api","https://uploads.github.com/repos/"+REPO+"/releases/"+str(rel["id"])+"/assets?name="+n,"-X","POST","-H","Content-Type: application/octet-stream","--input",str(p)])
        obj=json.loads(a)
        req(obj["name"]==n and obj["state"]=="uploaded" and obj["size"]==NAMES[n][0] and obj["digest"]=="sha256:"+NAMES[n][1],"UPLOAD_RECEIPT")
        print("APP061_UPLOADED="+n+";ID="+str(obj["id"]))
    draft=api(BASE+"/releases/"+str(rel["id"]))
    req(draft["draft"] is True and draft["target_commitish"]==SOURCE and {a["name"] for a in draft["assets"]}==set(NAMES) and len(draft["assets"])==4,"DRAFT_ASSETS")
    final=api(BASE+"/releases/"+str(rel["id"]),"PATCH",{"draft":False,"make_latest":"false"})
    req(final["draft"] is False and final["target_commitish"]==SOURCE,"PUBLISHED_IDENTITY")
    print("APP061_RELEASE_CREATED="+str(final["id"]))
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
        print("APP061_REMOTE_ASSET="+n+";ID="+str(a["id"])+";BYTES="+str(len(b))+";SHA256="+sha(b))
    query=q(rel["id"],assets[ZIP]["id"])
    req(verify_release(query,repo,tag,commit,rel,pr)==ZIP,"V4_RELEASE")
    files=checked_site(query,folder/ZIP)
    receipt=verify_web01_original_sidecars(query,files,folder)
    req(receipt["source"]==SOURCE and len(files)==17,"V4_RECEIPT")
    print("APP061_OFFICIAL_FIXED_V4_ADMISSION=PASS;RELEASE="+str(rel["id"])+";ASSET="+str(assets[ZIP]["id"]))
if __name__=="__main__":
    try:
        {"verify":before,"issue":issue,"readback":readback}[sys.argv[1]]()
    except Exception as e:
        print("APP061_STOP="+(str(e)[:100] if isinstance(e,ValueError) else type(e).__name__))
        sys.exit(1)
