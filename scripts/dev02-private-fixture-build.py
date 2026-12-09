import hashlib,json,os,shutil,subprocess,sys,tarfile
from pathlib import Path
D=Path(os.environ['RUNNER_TEMP'])/'d02-fixture-remote'
S=Path('private-dev02').resolve(); C=Path('private-sys02').resolve()
P=D/'consumer'; P.mkdir(mode=0o700)
old=D/'dev-web-starter-v0.1.0.tar.gz'
def hashfile(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert old.stat().st_size==6810799 and hashfile(old)=='41ad25abcca4af11344608df94b71317d6a8fb54f128bc44206de28911fbaec4'
with tarfile.open(old,'r:gz') as t:t.extractall(P,filter='data')
assert (P/'VERSION').read_text().strip()=='0.0.0'
assert not (P/'app/Providers/IsolatedConsumerProvider.php').exists()
assert not (P/'.env').exists()
changes={'examples/laravel13/app/Engineering/S02UpgradeAction.php':'app/Engineering/S02UpgradeAction.php',
 **{'examples/laravel13/starter-overlay/app/Engineering/'+n:'app/Engineering/'+n for n in ['ConsumerUpgrade.php','GitHubUpdateSource.php','OfficialAssetTransfer.php','OfficialUpdateAdmission.php','OfficialUpdatePackage.php','PreviousFull.php','UpdateAuthorization.php','UpdateIdentity.php']},
 'examples/laravel13/starter-overlay/config/vfstarter.php':'config/vfstarter.php',
 'src/Update/CodePackageInspector.php':'app/Shared/VFWeb/Update/CodePackageInspector.php',
 'src/Update/FullCodeInventory.php':'app/Shared/VFWeb/Update/FullCodeInventory.php'}
for src,dst in changes.items():
    shutil.copyfile(S/src,P/dst)
for n in ('GitHubClient.php','RepositoryIdentity.php','UpdateAdapter.php','UpdateCore.php'):
    shutil.copyfile(C/'update-core/php/src'/n,P/'app/Shared/S02'/n)
(P/'app/Shared/S02/Schema').mkdir(exist_ok=True)
shutil.copyfile(C/'schemas/update-manifest-v1.schema.json',P/'app/Shared/S02/Schema/update-manifest-v1.schema.json')
a=json.loads((P/'VF_ADOPTION.json').read_text()); a.update(d02='818712c46cc491fc1fbed39fe69a94f337456c6a',s02='46d2987c529638e2bf47c6c11d98f784c1fe92f6',s02_tree='323608178c254769286e3e001eeb3e53ccd798b6',s02_version='1.1.0',state='D02_FIXTURE_REMOTE_TEST_ONLY')
(P/'VF_ADOPTION.json').write_text(json.dumps(a,indent=2)+'\n')
def git(*args):
    return subprocess.check_output(['git','-C',str(P),*args],stderr=subprocess.STDOUT,text=True).strip()
git('init','-b','fixture');git('config','user.name','D02 controlled fixture');git('config','user.email','d02-fixture@invalid.example')
sys.path.insert(0,str(S/'tooling'));import consumer_packages as pack
rows={}
for v,label in [('98.0.1','llhzx2018/core-free-runner-private'),('98.0.2','llhzx2018/system-runner-private')]:
    (P/'VERSION').write_text(v+'\n')
    (P/'app/Engineering/FixtureGeneration.php').write_text('<?php return '+repr(v)+';\n')
    git('add','.');git('commit','-m','D02-FIXTURE test-only generation '+v)
    sha=git('rev-parse','HEAD');tree=git('rev-parse','HEAD^{tree}')
    path=D/('d02-fixture-full-'+v+'.zip');pack.full(P,sha,'D02-FIXTURE',label,path,1334919371)
    rows[v]={'source':sha,'tree':tree,'asset':path.name,'bytes':path.stat().st_size,'sha256':hashfile(path)}
old=D/rows['98.0.1']['asset']; new=D/rows['98.0.2']['asset']
atomic=D/'d02-fixture-atomic-98.0.2.zip'
pack.atomic(old,new,atomic,1334919371,hashfile(old))
rows['atomic']={'asset':atomic.name,'bytes':atomic.stat().st_size,'sha256':hashfile(atomic)}
(D/'build.json').write_text(json.dumps(rows,sort_keys=True))
print('D02_REMOTE_FIXTURE_BUILD='+json.dumps(rows,sort_keys=True),flush=True)
