import json,os,subprocess,urllib.request,urllib.error
R='llhzx2018/system-runner-private'; ID=1334919371
BR='temporary/d02-fixture-818712c4-source'; BASE='a1c207015ebfb7a21f4047ad625d663b31951770'
OLD='4b4fe1ac7b26ec6e392b74a8d79238171be0d6b5'; NEW='9dcbc901fbc45e1bec31772fa01682eedbac914a'
pairs={OLD:'4d614b70c1c2e5a74b91d198157cf0c63af964b2',NEW:'411c753a20b0c2a18c7584e3d8b8a7f1e63fe254'}
token=os.environ['GH_TOKEN'];assert token
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):return None
opener=urllib.request.build_opener(NoRedirect())
def call(method,suffix,body=None):
    req=urllib.request.Request('https://api.github.com/repos/'+R+suffix,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','Content-Type':'application/json','X-GitHub-Api-Version':'2022-11-28'},data=None if body is None else json.dumps(body).encode(),method=method)
    try:
        with opener.open(req,timeout=30) as r:return r.status,json.load(r) if r.status!=204 else None
    except urllib.error.HTTPError as e:return e.code,None
def need(cond,code):
    if not cond:raise RuntimeError(code)
status,r=call('GET','');need(status==200 and r['id']==ID and r['private'] and r['default_branch']=='main' and r['permissions']['push'],'TARGET_IDENTITY')
status,m=call('GET','/git/ref/heads/main');need(status==200 and m['object']['sha']==BASE,'MAIN_CHANGED')
for sha,tree in pairs.items():
    status,m=call('GET','/git/commits/'+sha)
    need(status==200 and m['sha']==sha and m['tree']['sha']==tree,'EXACT_SOURCE_UNAVAILABLE')
for suffix in ['/git/ref/heads/'+BR,'/git/ref/tags/v98.0.1','/git/ref/tags/v98.0.2','/releases/tags/v98.0.1','/releases/tags/v98.0.2','/contents/projects/D02-FIXTURE.json?ref=main']:
    status,_=call('GET',suffix);need(status==404,'COLLISION_OR_READ_ERROR')
status,m=call('GET','/git/matching-refs/heads/'+BR);need(status==200 and m==[],'REF_NOT_ABSENT')
# Only restore the missing, explicitly authorized test ref. No push, no force,
# no modification of the already-proven source objects or protected baseline.
status,row=call('POST','/git/refs',{'ref':'refs/heads/'+BR,'sha':NEW})
print('D02_RESTORE_REF_HTTP='+str(status),flush=True)
need(status==201 and row['ref']=='refs/heads/'+BR and row['object']['sha']==NEW,'REF_CREATION_NOT_PROVEN')
status,row=call('GET','/git/ref/heads/'+BR)
need(status==200 and row['object']['sha']==NEW and row['ref']=='refs/heads/'+BR,'REST_REF_NOT_PROVEN')
r=subprocess.run(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','ls-remote','--exit-code','https://github.com/'+R+'.git','refs/heads/'+BR],capture_output=True,text=True,timeout=30)
need(r.returncode==0 and r.stdout.strip()==NEW+'\trefs/heads/'+BR,'GIT_REF_NOT_PROVEN')
print('D02_RESTORED_EXACT_REF='+NEW)
print('D02_REST_AND_GIT_REF=PASS')
