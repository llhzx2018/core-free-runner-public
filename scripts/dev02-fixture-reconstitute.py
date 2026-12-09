import hashlib,json,os,shutil,subprocess,sys,tarfile
from pathlib import Path
D=Path(os.environ['RUNNER_TEMP'])/'d02-fixture-remote'
S=Path('private-dev02').resolve()
P=Path('private-fixture').resolve()
O=D/'historical-starter';O.mkdir(mode=0o700)
A=D/'dev-web-starter-v0.1.0.tar.gz'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert A.stat().st_size==6810799 and sha(A)=='41ad25abcca4af11344608df94b71317d6a8fb54f128bc44206de28911fbaec4'
with tarfile.open(A,'r:gz') as t:t.extractall(O,filter='data')
assert (O/'VERSION').read_text().strip()=='0.0.0'
assert not (O/'.env').exists() and not (O/'app/Providers/IsolatedConsumerProvider.php').exists()
def git(*args):
    return subprocess.check_output(['git','-C',str(P),*args],stderr=subprocess.STDOUT,text=True).strip()
# Both independently committed source objects already exist on the private
# remote. Reconstitute only ignored frozen runtime dependencies from the
# immutable original Starter, not any tracked source.
for path in ('vendor','public/build'):
    assert (O/path).is_dir() and not (P/path).exists()
    shutil.copytree(O/path,P/path,symlinks=True)
sys.path.insert(0,str(S/'tooling'));import consumer_packages as pack
pairs={'98.0.1':('4b4fe1ac7b26ec6e392b74a8d79238171be0d6b5','4d614b70c1c2e5a74b91d198157cf0c63af964b2','llhzx2018/core-free-runner-private'),
       '98.0.2':('9dcbc901fbc45e1bec31772fa01682eedbac914a','411c753a20b0c2a18c7584e3d8b8a7f1e63fe254','llhzx2018/system-runner-private')}
B={}
for v,(source,tree,label) in pairs.items():
    git('checkout','--detach',source)
    assert git('rev-parse','HEAD')==source and git('rev-parse','HEAD^{tree}')==tree and not git('status','--porcelain')
    assert (P/'VERSION').read_text().strip()==v
    path=D/('d02-fixture-full-'+v+'.zip')
    pack.full(P,source,'D02-FIXTURE',label,path,1334919371)
    B[v]={'source':source,'tree':tree,'asset':path.name,'bytes':path.stat().st_size,'sha256':sha(path)}
old=D/B['98.0.1']['asset'];new=D/B['98.0.2']['asset'];atomic=D/'d02-fixture-atomic-98.0.2.zip'
pack.atomic(old,new,atomic,1334919371,sha(old))
B['atomic']={'asset':atomic.name,'bytes':atomic.stat().st_size,'sha256':sha(atomic)}
(D/'build.json').write_text(json.dumps(B,sort_keys=True))
orig={'98.0.1':'c80e71072dbd28bbba559fdebb39b927e3a945331eb4171115ae2dd4c2bf814b','98.0.2':'1c839c6f2882e2cc2a27002f7b8b832fe13f37922d3a467102457703e2fbf694','atomic':'7abaabd86a9d94dec6bb05f22bc7fe22aff4fc023c2c6a8b83663c1b2b8c64c7'}
print('D02_RECONSTITUTED_TEST_BYTES='+json.dumps(B,sort_keys=True),flush=True)
print('D02_ORIGINAL_TEST_BYTES_EQUAL='+str(all(B[k]['sha256']==v for k,v in orig.items())).upper(),flush=True)
