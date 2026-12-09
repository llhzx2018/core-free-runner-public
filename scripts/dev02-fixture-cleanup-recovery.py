import os,json,urllib.request,urllib.error,subprocess
R='llhzx2018/system-runner-private'; ID=1334919371
pairs={'v98.0.1':'4b4fe1ac7b26ec6e392b74a8d79238171be0d6b5','v98.0.2':'9dcbc901fbc45e1bec31772fa01682eedbac914a'}
BR='temporary/d02-fixture-818712c4-source'
token=os.environ['GH_TOKEN']
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
opener=urllib.request.build_opener(NoRedirect())
def api(method,path):
    req=urllib.request.Request('https://api.github.com/repos/'+R+path,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'},method=method)
    try:
        with opener.open(req,timeout=25) as r:return r.status,json.load(r) if r.status!=204 else None
    except urllib.error.HTTPError as e:return e.code,None
code,r=api('GET','');assert code==200 and r['id']==ID and r['private'] and r['default_branch']=='main'
for tag,sha in pairs.items():
    code,r=api('GET','/releases/tags/'+tag)
    if code==200:
        assert r['target_commitish']==sha and r['name']=='D02-FIXTURE TEST ONLY '+tag[1:]
        assert api('DELETE','/releases/'+str(r['id']))[0]==204
    else:assert code==404
    code,r=api('GET','/git/ref/tags/'+tag)
    if code==200:
        assert r['object']['sha']==sha
        assert api('DELETE','/git/refs/tags/'+tag)[0]==204
    else:assert code==404
code,r=api('GET','/git/ref/heads/'+BR)
if code==200:
    assert r['object']['sha']==pairs['v98.0.2']
    assert api('DELETE','/git/refs/heads/'+BR)[0]==204
else:assert code==404
print('D02_FAILURE_CLEANUP=PASS')
