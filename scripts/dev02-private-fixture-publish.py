import json,os,subprocess,urllib.request,urllib.error,hashlib
from pathlib import Path
R='llhzx2018/system-runner-private'; ID=1334919371
BR='temporary/d02-fixture-818712c4-source'; BASE='a1c207015ebfb7a21f4047ad625d663b31951770'
D=Path(os.environ['RUNNER_TEMP'])/'d02-fixture-remote'; P=D/'consumer'
B=json.loads((D/'build.json').read_text())
token=os.environ['GH_TOKEN'];assert token
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
opener=urllib.request.build_opener(NoRedirect())
def api(path,missing=False):
    req=urllib.request.Request('https://api.github.com/repos/'+R+path,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'},method='GET')
    try:
        with opener.open(req,timeout=30) as r:return json.load(r)
    except urllib.error.HTTPError as e:
        if missing and e.code==404:return None
        raise RuntimeError('FIXTURE_READ_HTTP_'+str(e.code)) from None
def cmd(*args):
    r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if r.returncode:raise RuntimeError('FIXTURE_COMMAND_FAILED_'+args[0])
    return r.stdout
def git(*args):return cmd('git','-C',str(P),*args).strip()
def check():
    r=api('')
    assert r['id']==ID and r['private'] is True and r['default_branch']=='main' and r['permissions']['push'] is True
    assert api('/branches/main')['commit']['sha']==BASE
    assert api('/releases?per_page=10')==[]
    assert api('/contents/projects/D02-FIXTURE.json?ref=main',True) is None
    assert api('/git/ref/heads/'+BR,True) is None
    for v in ('98.0.1','98.0.2'):
        assert api('/git/ref/tags/v'+v,True) is None and api('/releases/tags/v'+v,True) is None
def filecheck(row):
    p=D/row['asset']
    with p.open('rb') as f:assert p.stat().st_size==row['bytes'] and hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
    return str(p)
def cleanup():
    # Only remove objects whose identity and exact onecase marker are ours.
    for v in ('98.0.2','98.0.1'):
        tag='v'+v;rel=api('/releases/tags/'+tag,True)
        if rel is not None:
            assert rel['name']=='D02-FIXTURE TEST ONLY '+v and rel['target_commitish']==B[v]['source']
            cmd('gh','release','delete',tag,'--repo',R,'--yes')
        ref=api('/git/ref/tags/'+tag,True)
        if ref is not None:
            assert ref['object']['sha']==B[v]['source'] and ref['object']['type']=='commit'
            cmd('gh','api','--method','DELETE','repos/'+R+'/git/refs/tags/'+tag)
    ref=api('/git/ref/heads/'+BR,True)
    if ref is not None:
        assert ref['object']['sha']==B['98.0.2']['source']
        cmd('gh','api','--method','DELETE','repos/'+R+'/git/refs/heads/'+BR)
    print('D02_FIXTURE_PARTIAL_REMOTE_CLEANUP=PASS')
check()
try:
    assert git('rev-parse','HEAD')==B['98.0.2']['source']
    assert git('rev-parse','HEAD^{tree}')==B['98.0.2']['tree']
    assert not git('status','--porcelain')
    old=filecheck(B['98.0.1']);atomic=filecheck(B['atomic'])
    git('-c','credential.helper=','-c','credential.helper=!gh auth git-credential','push','https://github.com/'+R+'.git','HEAD:refs/heads/'+BR)
    assert api('/git/ref/heads/'+BR)['object']['sha']==B['98.0.2']['source']
    rows={}
    for v,asset,row in [('98.0.1',old,B['98.0.1']),('98.0.2',atomic,B['atomic'])]:
        tag='v'+v
        remote=api('/commits/'+B[v]['source'])
        assert remote['sha']==B[v]['source'] and remote['commit']['tree']['sha']==B[v]['tree']
        cmd('gh','release','create',tag,asset,'--repo',R,'--target',B[v]['source'],'--title','D02-FIXTURE TEST ONLY '+v,'--notes','Owner-approved one-time private disposable DEV02 fixture. NOT A PRODUCT RELEASE. Cleanup after verification.')
        rel=api('/releases/tags/'+tag);ref=api('/git/ref/tags/'+tag)
        assert rel['tag_name']==tag and rel['name']=='D02-FIXTURE TEST ONLY '+v and rel['target_commitish']==B[v]['source'] and not rel['draft'] and not rel['prerelease']
        assert ref['object']['type']=='commit' and ref['object']['sha']==B[v]['source']
        a=rel['assets'];assert len(a)==1 and a[0]['name']==row['asset'] and a[0]['size']==row['bytes'] and a[0]['digest']=='sha256:'+row['sha256']
        rows[v]={'release_id':rel['id'],'asset_id':a[0]['id'],'tag':tag,**row,'source':B[v]['source'],'tree':B[v]['tree']}
    assert api('/branches/main')['commit']['sha']==BASE
    print('D02_REMOTE_TEST_RELEASES='+json.dumps(rows,sort_keys=True),flush=True)
    print('D02_PRIVATE_FIXTURE_ISSUE=PASS',flush=True)
except BaseException:
    cleanup()
    raise
