import hashlib,json,os,shutil,subprocess,sys,tarfile
from pathlib import Path
D=Path(os.environ['RUNNER_TEMP'])/'d02-schema-fixture'
S=Path('private-dev02').resolve();P=Path('private-fixture').resolve()
O=D/'historical-starter';O.mkdir(mode=0o700)
A=D/'dev-web-starter-v0.1.0.tar.gz'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert A.stat().st_size==6810799 and sha(A)=='41ad25abcca4af11344608df94b71317d6a8fb54f128bc44206de28911fbaec4'
with tarfile.open(A,'r:gz') as t:t.extractall(O,filter='data')
for path in ('vendor','public/build'):
    assert (O/path).is_dir() and not (P/path).exists()
    shutil.copytree(O/path,P/path,symlinks=True)
def git(*args):return subprocess.check_output(['git','-C',str(P),*args],stderr=subprocess.STDOUT,text=True).strip()
sys.path.insert(0,str(S/'tooling'));import consumer_packages as pack
B=json.loads((D/'sources.json').read_text())
for version,row in B.items():
    git('checkout','--detach',row['source'])
    assert git('rev-parse','HEAD')==row['source'] and git('rev-parse','HEAD^{tree}')==row['tree'] and not git('status','--porcelain')
    assert (P/'VERSION').read_text().strip()==version
    for src,dst in [('src/Update/CodePackageInspector.php','app/Shared/VFWeb/Update/CodePackageInspector.php')]+[('examples/laravel13/starter-overlay/app/Engineering/'+n,'app/Engineering/'+n) for n in ['OfficialUpdatePackage.php','ConsumerUpgrade.php','PreviousFull.php']]:
        assert (P/dst).read_bytes()==(S/src).read_bytes()
    path=D/('d02-fixture-full-'+version+'.zip')
    pack.full(P,row['source'],'D02-FIXTURE','llhzx2018/core-free-runner-private' if version=='98.0.3' else 'llhzx2018/system-runner-private',path,1334919371)
    row.update(asset=path.name,bytes=path.stat().st_size,sha256=sha(path))
old=D/B['98.0.3']['asset'];new=D/B['98.0.4']['asset'];atomic=D/'d02-fixture-atomic-98.0.4.zip'
pack.atomic(old,new,atomic,1334919371,sha(old))
B['atomic']={'asset':atomic.name,'bytes':atomic.stat().st_size,'sha256':sha(atomic)}
(D/'build.json').write_text(json.dumps(B,sort_keys=True))
print('D02_SCHEMA_VALID_TEST_BUILD='+json.dumps(B,sort_keys=True),flush=True)
