import json,os,subprocess,urllib.request,urllib.error,base64
from pathlib import Path
R='llhzx2018/system-runner-private'; ID=1334919371
BR='temporary/d02-fixture-818712c4-source'; BASE='a1c207015ebfb7a21f4047ad625d663b31951770'
OLD='9dcbc901fbc45e1bec31772fa01682eedbac914a'; OLD_TREE='411c753a20b0c2a18c7584e3d8b8a7f1e63fe254'
D=Path(os.environ['RUNNER_TEMP'])/'d02-schema-fixture';D.mkdir(mode=0o700)
S=Path('private-dev02').resolve()
token=os.environ['GH_TOKEN']
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
opener=urllib.request.build_opener(NoRedirect())
def api(method,path,body=None,expected=200):
    req=urllib.request.Request('https://api.github.com/repos/'+R+path,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','Content-Type':'application/json','X-GitHub-Api-Version':'2022-11-28'},data=None if body is None else json.dumps(body).encode(),method=method)
    try:
        with opener.open(req,timeout=30) as r:
            assert r.status==expected
            return json.load(r) if r.status!=204 else None
    except urllib.error.HTTPError as e:raise RuntimeError('D02_FIXTURE_API_HTTP_'+str(e.code)) from None
def check(cond,label):
    if not cond:raise RuntimeError(label)
r=api('GET','')
check(r['id']==ID and r['private'] is True and r['default_branch']=='main' and r['permissions']['push'] is True,'TARGET_IDENTITY')
check(api('GET','/git/ref/heads/main')['object']['sha']==BASE,'MAIN_CHANGED')
check(api('GET','/git/ref/heads/'+BR)['object']['sha']==OLD,'ORIGINAL_REF_CHANGED')
check(api('GET','/git/commits/'+OLD)['tree']['sha']==OLD_TREE,'SOURCE_TREE_CHANGED')
oldrel=[('v98.0.1',474971259,'4b4fe1ac7b26ec6e392b74a8d79238171be0d6b5'),('v98.0.2',474971336,OLD)]
for tag,rid,sha in oldrel:
    r=api('GET','/releases/tags/'+tag)
    check(r['id']==rid and r['name']=='D02-FIXTURE TEST ONLY '+tag[1:] and r['target_commitish']==sha,'OLD_RELEASE_CHANGED')
    check(api('GET','/git/ref/tags/'+tag)['object']['sha']==sha,'OLD_TAG_CHANGED')
adoption=api('GET','/contents/VF_ADOPTION.json?ref='+OLD)
a=json.loads(base64.b64decode(adoption['content']))
a['d02']='54f4382de95b2b5fee4ec3d99d37ba4241c4ae40';a['state']='D02_FIXTURE_REMOTE_TEST_ONLY'
changes={
 'app/Shared/VFWeb/Update/CodePackageInspector.php':'src/Update/CodePackageInspector.php',
 **{'app/Engineering/'+n:'examples/laravel13/starter-overlay/app/Engineering/'+n for n in ['OfficialUpdatePackage.php','ConsumerUpgrade.php','PreviousFull.php']}
}
entries=[{'path':dst,'type':'blob','mode':'100644','content':(S/src).read_text()} for dst,src in changes.items()]
entries.append({'path':'VF_ADOPTION.json','type':'blob','mode':'100644','content':json.dumps(a,indent=2)+'\n'})
rows={};parent=OLD;tree=OLD_TREE
for version in ('98.0.3','98.0.4'):
    # New generations use the corrected protected code in FULL from birth;
    # the subsequent Atomic changes only the version and fixture file.
    ts=entries if version=='98.0.3' else []
    ts=ts+[{'path':'VERSION','type':'blob','mode':'100644','content':version+'\n'},
           {'path':'app/Engineering/FixtureGeneration.php','type':'blob','mode':'100644','content':"<?php return '"+version+"';\n"}]
    tr=api('POST','/git/trees',{'base_tree':tree,'tree':ts},201)['sha']
    cr=api('POST','/git/commits',{'message':'D02-FIXTURE TEST ONLY formal schema generation '+version,'tree':tr,'parents':[parent],'author':{'name':'D02 fixture','email':'d02-fixture@invalid.example'}},201)['sha']
    read=api('GET','/git/commits/'+cr)
    check(read['sha']==cr and read['tree']['sha']==tr and [x['sha'] for x in read['parents']]==[parent],'NEW_SOURCE_READBACK')
    rows[version]={'source':cr,'tree':tr}
    parent=cr;tree=tr
(D/'sources.json').write_text(json.dumps(rows,sort_keys=True))
check(api('GET','/git/ref/heads/'+BR)['object']['sha']==OLD,'CONCURRENT_REF_CHANGE')
r=api('PATCH','/git/refs/heads/'+BR,{'sha':parent,'force':False})
check(r['object']['sha']==parent and api('GET','/git/ref/heads/'+BR)['object']['sha']==parent,'NEW_REF_READBACK')
ls=subprocess.run(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','ls-remote','--exit-code','https://github.com/'+R+'.git','refs/heads/'+BR],capture_output=True,text=True,timeout=30)
check(ls.returncode==0 and ls.stdout.strip()==parent+'\trefs/heads/'+BR,'NEW_REF_GIT_READBACK')
print('D02_CORRECTED_TEST_SOURCES='+json.dumps(rows,sort_keys=True),flush=True)
for tag,rid,sha in oldrel:
    r=api('GET','/releases/tags/'+tag);check(r['id']==rid and r['target_commitish']==sha,'OLD_RELEASE_CHANGED')
    api('DELETE','/releases/'+str(rid),expected=204)
    check(api('GET','/git/ref/tags/'+tag)['object']['sha']==sha,'OLD_TAG_CHANGED')
    api('DELETE','/git/refs/tags/'+tag,expected=204)
check(api('GET','/releases?per_page=10')==[],'OLD_RELEASE_CLEANUP')
print('D02_PREVIOUS_TEST_RELEASES_CLEANED=PASS')
