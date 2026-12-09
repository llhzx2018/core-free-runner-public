"""Read-only preactivation proof: exact issued clients, exact existing historical bridge."""
import base64
import hashlib
import json
import os
import pathlib
import pty
import select
import secrets
import stat
import subprocess
import sys
import time
import zipfile

APP = "repos/llhzx2018/app-start-new"
SRC = pathlib.Path(".private-app07-bridge").resolve()
ROOT = pathlib.Path(os.environ["RUNNER_TEMP"]) / ("app07-history-" + os.environ["GITHUB_RUN_ID"])
SITE = ROOT / "issued-client"
CANDIDATE = "6573efa4b497d686697963aa2d8e570c0107511e"
BRIDGE = SRC / "scripts/p11-issued-upgrade-bridge.php"
FULLS = {
    "0.1.0": (816883464, 9772762, "900acac61011f1b0bc88d0e4b20d552d502f24f74db02b8a0834cae01ababc26", "ebda8c58d49fde32ad7cbf403777b701e2a3218f"),
    "0.1.3": (841368798, 9782905, "18a1dd84f3f7f37b0f71b45a7080ead506548d39d04205b027799c5e72391d2d", "bba7e96bd0c3dc7fd5ff2daea2a298efef7a7186"),
}
def need(ok, code):
    if not ok:
        raise ValueError(code)
def call(args, *, env=None, cwd=None, timeout=180):
    p = subprocess.run(args, env=env, cwd=cwd, capture_output=True, timeout=timeout)
    if p.returncode:
        raise ValueError("COMMAND_FAILED_" + str(p.returncode))
    return p.stdout
def api(path):
    return json.loads(call(["gh", "api", path]))
def digest(data):
    return hashlib.sha256(data).hexdigest()
def download(version):
    aid, size, expected, source = FULLS[version]
    d = call(["gh", "api", APP+"/releases/assets/"+str(aid), "-H", "Accept: application/octet-stream"])
    need(len(d)==size and digest(d)==expected,"ORIGINAL_FULL_"+version)
    path=ROOT/("official-"+version+".zip")
    path.write_bytes(d)
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read("vf-startnew-full-manifest.json"))
        need(m["source_sha"]==source and m["version"]==version and z.read("VERSION").strip()==version.encode(),"FULL_IDENTITY")
    return path
def extract(path):
    SITE.mkdir(mode=0o700)
    with zipfile.ZipFile(path) as z:
        names=set()
        for entry in z.infolist():
            rel=pathlib.PurePosixPath(entry.filename)
            need(entry.filename not in names and not rel.is_absolute() and ".." not in rel.parts
                 and "\\" not in entry.filename and (entry.external_attr>>16 & 0o170000) in (0,stat.S_IFREG,stat.S_IFDIR),"ZIP_PATH")
            names.add(entry.filename)
            out=SITE.joinpath(*rel.parts)
            if entry.is_dir():
                out.mkdir(mode=0o700,parents=True,exist_ok=True)
            else:
                out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                with out.open("xb") as f:
                    f.write(z.read(entry))
    for rel in ("bootstrap/cache","storage/framework/cache/data","storage/framework/cache/locks",
                "storage/framework/sessions","storage/framework/testing","storage/framework/views",
                "storage/logs","storage/app/private","storage/app/public"):
        p=SITE/rel
        p.mkdir(mode=0o700,parents=True,exist_ok=True)
        p.chmod(0o700)

def run_bridge(password, env, old, new):
    master, slave=pty.openpty()
    p=subprocess.Popen(["php",str(BRIDGE),str(SITE)],cwd=SITE,env=env,stdin=slave,stdout=slave,stderr=slave,
                       start_new_session=True)
    os.close(slave)
    data=b""
    sent_password=False
    confirmed=False
    deadline=time.monotonic()+300
    try:
        while time.monotonic()<deadline:
            readable,_,_=select.select([master],[],[],0.2)
            if readable:
                try:
                    chunk=os.read(master,8192)
                except OSError:
                    break
                if not chunk:
                    break
                data+=chunk
                need(len(data)<1024*1024,"PTY_OUTPUT_LIMIT")
                if not sent_password and b"Administrator password:" in data:
                    os.write(master,password.encode()+b"\n")
                    sent_password=True
                if not confirmed and b"Type YES to apply:" in data:
                    need(("Verified Atomic "+old+" -> "+new).encode() in data,"BRIDGE_ROUTE")
                    os.write(master,b"YES\n")
                    confirmed=True
            elif p.poll() is not None:
                break
        if p.poll() is None:
            p.wait(timeout=5)
        if p.returncode!=0 or not (sent_password and confirmed) or ("P11_ISSUED_ATOMIC_COMMITTED="+old+"->"+new).encode() not in data:
            import re
            m=re.search(rb"P11_ISSUED_UPGRADE_NOT_PROVEN;PHASE=([a-z-]{1,40})",data)
            raise ValueError("BRIDGE_"+old+"_FAILED_"+(m[1].decode() if m else "UNCLASSIFIED"))
        print("APP07_REAL_HISTORICAL_HOP="+old+"->"+new+";PASS",flush=True)
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
        os.close(master)

def main():
    need(os.geteuid()!=0,"NONROOT_REQUIRED")
    ROOT.mkdir(mode=0o700,exist_ok=False)
    meta=api(APP)
    need(meta["id"]==1467167617 and meta["private"] is True and meta["default_branch"]=="main","PRIVATE_ID")
    need(call(["git","-C",str(SRC),"rev-parse","HEAD"]).decode().strip()=="5c348e3cbfcfd60af2dc9e4ba429fd6e9e450305","EXACT_BRIDGE_SOURCE")
    need(call(["git","-C",str(SRC),"hash-object",str(BRIDGE)]).decode().strip()=="b28068f2ff7ec11f6f885f7fa6dd5f0d18466914","EXACT_BRIDGE_BLOB")
    pr=api(APP+"/pulls/120")
    need(pr["draft"] is True and pr["merged"] is False and pr["head"]["sha"]==CANDIDATE,"DRAFT_HOLD")
    live=api(APP+"/contents/updates/channel.json?ref=main")
    candidate=api(APP+"/contents/updates/channel.json?ref="+CANDIDATE)
    need(live["sha"]=="550d0b9d71d1f6f9d7c0b75471f28eed242c2dcc","LIVE_CHANNEL_CHANGED")
    need(candidate["sha"]=="a2687ca7afde6fce3fdd42c9eab8e466ee76128e","CANDIDATE_CHANNEL_BLOB")
    manifest=json.loads(base64.b64decode(candidate["content"]))
    need(manifest["version"]=="0.1.4" and manifest["supported_from"]==["0.1.3"]
         and manifest["production_auto_apply"] is False and set(manifest["upgrade_routes"])=={"0.1.0","0.1.1","0.1.2"},"CANDIDATE_CONTRACT")
    (ROOT/"candidate-metadata.json").write_text(json.dumps(candidate))
    (ROOT/"candidate.json").write_text(json.dumps(manifest))
    old=download("0.1.0")
    target=download("0.1.3")
    extract(old)
    # Copy only the exact existing verifier declaration for a separate read-only candidate
    # metadata fixture. The actual CLI hops below use the unmodified bridge file and live channel.
    source=BRIDGE.read_text()
    start=source.index("    final class P11IssuedHistoricalRouteVerifier")
    end=source.index("    final class P11IssuedHistoricalAssetTransfer",start)
    (ROOT/"route-verifier.php").write_text("<?php\n"+source[start:end])
    (ROOT/"seed.php").write_text("""<?php
chdir($argv[1]);
require 'vendor/autoload.php';
$app=require 'bootstrap/app.php';
$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();
$request=Illuminate\\Http\\Request::create('https://app07-history.invalid/setup','POST');
$request->server->set('HTTPS','on');
$result=(new App\\Support\\InstallationClaimService())->claim($request,[
 'site_name'=>'APP07 Isolated historical proof','admin_username'=>'owner_history',
 'admin_email'=>'history@example.invalid','admin_password'=>getenv('APP07_SYNTHETIC_PASSWORD'),'database_engine'=>'sqlite',
]);
if(($result['installed']??false)!==true) exit(31);
$now='2026-12-09 00:00:00';
$cat=Illuminate\\Support\\Facades\\DB::table('categories')->insertGetId([
 'title'=>'APP07 Historical Canary','visibility'=>'private','parent_id'=>null,'created_at'=>$now,'updated_at'=>$now,
]);
Illuminate\\Support\\Facades\\DB::table('links')->insert([
 'category_id'=>$cat,'title'=>'APP07 Historical Link','url'=>'https://canary.invalid/history?keep=1',
 'description'=>'synthetic history','visibility'=>'private','created_at'=>$now,'updated_at'=>$now,
]);
foreach(['private','public'] as $bucket){
 $dir=storage_path('app/'.$bucket.'/uploads');
 if(!is_dir($dir)) mkdir($dir,0700,true);
 chmod($dir,0700);
 $path=$dir.'/app07-history.txt'; file_put_contents($path,'history-'.$bucket);chmod($path,0600);
}
echo "APP07_HISTORY_SYNTHETIC_ISSUED_INSTALL=PASS\\n";
""")
    (ROOT/"probe.php").write_text("""<?php
chdir($argv[1]);
require 'vendor/autoload.php';
require $argv[2];
$app=require 'bootstrap/app.php';
$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();
$token=(string)getenv('GH_TOKEN');
P11IssuedHistoricalRouteVerifier::$source='0.1.0';
$v=new P11IssuedHistoricalRouteVerifier();
$live=$v->inspect($token);
if(!is_array($live)||($live['version']??null)!=='0.1.1')exit(40);
(new App\\Support\\UpdateCredentialStore())->replaceVerified($token,fn(string $candidate):bool=>$v->verify($candidate));
echo "APP07_HISTORY_SAVED_EXISTING_READ_AUTHORIZATION=PASS\\n";
// Fixture is ONLY the exact draft channel HTTP contents response. Official Release,
// Tag and repository metadata remain live and are still checked by the actual verifier.
$metadata=json_decode(file_get_contents($argv[3]),true,16,JSON_THROW_ON_ERROR);
Illuminate\\Support\\Facades\\Http::fake([
 P11IssuedHistoricalRouteVerifier::CHANNEL_API=>Illuminate\\Support\\Facades\\Http::response($metadata,200),
]);
foreach(['0.1.0'=>'0.1.1','0.1.1'=>'0.1.2','0.1.2'=>'0.1.3'] as $from=>$to){
 P11IssuedHistoricalRouteVerifier::$source=$from;
 $m=$v->inspect($token);
 if(!is_array($m)||($m['supported_from']??null)!==[$from]||($m['version']??null)!==$to||($m['production_auto_apply']??null)!==false)exit(41);
 echo 'APP07_DRAFT_CHANNEL_ACTUAL_CONSUMER_FIXTURE='.$from.'->'.$to.";PASS\\n";
}
""")
    (ROOT/"check.php").write_text("""<?php
chdir($argv[1]);
require 'vendor/autoload.php';
$app=require 'bootstrap/app.php';
$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();
$version=$argv[2];
$marker=json_decode(file_get_contents(config('vf-install.marker_path')),true,16,JSON_THROW_ON_ERROR);
if(trim(file_get_contents(base_path('VERSION')))!==$version||($marker['version']??null)!==$version
 ||(new App\\Support\\InstalledAtomicUpgradeService())->status()['recovery_required']!==false||app()->isDownForMaintenance())exit(51);
if((string)Illuminate\\Support\\Facades\\DB::table('links')->where('title','APP07 Historical Link')->value('url')!=='https://canary.invalid/history?keep=1')exit(52);
foreach(['private','public'] as $bucket){
 if(file_get_contents(storage_path('app/'.$bucket.'/uploads/app07-history.txt'))!=='history-'.$bucket)exit(53);
}
$token=(new App\\Support\\UpdateCredentialStore())->token();
if(!is_string($token)||!hash_equals(getenv('APP07_TEST_TOKEN_SHA'),hash('sha256',$token)))exit(54);
if($version==='0.1.3'){
 (new App\\Support\\InstalledFullGenerationInventory())->verify(base_path(),$argv[3],
 '18a1dd84f3f7f37b0f71b45a7080ead506548d39d04205b027799c5e72391d2d',
 '0.1.3','bba7e96bd0c3dc7fd5ff2daea2a298efef7a7186');
}
echo 'APP07_HISTORY_REBOOT_DATA_TOKEN='.$version.";PASS\\n";
""")
    env=dict(os.environ,APP_ENV="production",APP_DEBUG="false",APP_URL="https://app07-history.invalid",
             APP_MAINTENANCE_DRIVER="file",DB_CONNECTION="sqlite",DB_DATABASE=":memory:",CACHE_STORE="array",
             SESSION_DRIVER="array",QUEUE_CONNECTION="sync",MAIL_MAILER="array",LOG_CHANNEL="stderr",
             LARAVEL_STORAGE_PATH=str(SITE/"storage"),VF_INSTALL_ALLOW_UNMARKED_DEV="false",VF_INSTALL_DEV_CLAIM_ENABLED="false")
    password="APP07-History-"+secrets.token_hex(16)+"!aA1"
    seed_env=dict(env,APP07_SYNTHETIC_PASSWORD=password,APP_KEY="base64:"+base64.b64encode(os.urandom(32)).decode())
    out=call(["php",str(ROOT/"seed.php"),str(SITE)],env=seed_env,cwd=SITE)
    need(b"APP07_HISTORY_SYNTHETIC_ISSUED_INSTALL=PASS" in out,"SEED")
    print("APP07_HISTORY_SYNTHETIC_ISSUED_INSTALL=PASS",flush=True)
    env.pop("APP_KEY",None)
    out=call(["php",str(ROOT/"probe.php"),str(SITE),str(ROOT/"route-verifier.php"),str(ROOT/"candidate-metadata.json")],env=env,cwd=SITE)
    for marker in ("APP07_HISTORY_SAVED_EXISTING_READ_AUTHORIZATION=PASS",*[f"APP07_DRAFT_CHANNEL_ACTUAL_CONSUMER_FIXTURE=0.1.{i}->0.1.{i+1};PASS" for i in range(3)]):
        need(marker.encode() in out,"CANDIDATE_CONSUMER")
        print(marker,flush=True)
    env["APP07_TEST_TOKEN_SHA"]=digest(os.environ["GH_TOKEN"].encode())
    env.pop("GH_TOKEN",None)
    for i in range(3):
        oldv,newv=f"0.1.{i}",f"0.1.{i+1}"
        run_bridge(password,env,oldv,newv)
        out=call(["php",str(ROOT/"check.php"),str(SITE),newv,str(target)],env=env,cwd=SITE)
        marker=f"APP07_HISTORY_REBOOT_DATA_TOKEN={newv};PASS"
        need(marker.encode() in out,"HISTORY_REBOOT")
        print(marker,flush=True)
    need(api(APP+"/contents/updates/channel.json?ref=main")["sha"]==live["sha"],"CHANNEL_CHANGED")
    print("APP07_HISTORICAL_ACTUAL_CONSUMER_AND_DRAFT_ROUTE_ADMISSION=PASS",flush=True)

if __name__=="__main__":
    try:
        main()
    except Exception as e:
        print("APP07_HISTORY_STOP="+(str(e)[:120] if isinstance(e,ValueError) else type(e).__name__),flush=True)
        sys.exit(1)
