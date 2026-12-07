#!/usr/bin/env python3
"""Temporary DEV02 single-case publisher; no product builds or default writes."""
import copy, datetime as dt, hashlib, json, os, pathlib, stat, subprocess, sys, tarfile, urllib.error, urllib.request, zipfile
P=pathlib.Path
R='llhzx2018/dev-web'
G='llhzx2018/gov-doc'
S='llhzx2018/system-runner-public'
OWNER='llhzx2018'
BRANCH='validation/gov268-dev02-release-admission-20261207'
BASE='verification(DEV02): v0.1.0 exact original assets, NO PUBLISH'
GO='release(DEV02): v0.1.0 65260ea3 HOLD-f20870ee OWNER-FORMAL-GO'
TAG='v0.1.0'
SOURCE='65260ea3366a90923a08ec5d28e3946c150271c3'
REVIEW='e19408774b67e0b58a727144c431bb485a5ee774'
TREE='e0af2e13a97009bae7a147c8c9fbccc0fdea93df'
ORIG='6e171e06b0739c780faa3f5ecb793b7732fb9bc1'
ORIG_TREE='386c1795aa944196f709d6c11e02012ecf8e0953'
GOV='7d879eb41280f80d71d3d017c985fc247eb6ff8f'
HOLD='f20870ee0b41068bc0a5065095e35c2dfe5b33b1'
HOLD_BRANCH='dev02-v010-verified-artifact-hold'
ROOT='release-inputs/v0.1.0'
FILES={'dev-web-starter-v0.1.0.tar.gz':(6810799,'41ad25abcca4af11344608df94b71317d6a8fb54f128bc44206de28911fbaec4'),'dev-web-assets-v0.1.0.zip':(58185,'fdebab90493f262852a5adea6beca2697689ee11910edfed173e5f4ffd55faa2')}
CONTROL={'.github/workflows/dev02-v010-original-assets-onecase.yml','scripts/dev02-v010-original-assets-onecase.py'}
DIFF={'README.md','VERSION','docs/authority/ACCEPTANCE_MATRIX.md','docs/authority/CURRENT.md','docs/evidence/DEV02_V010_RELEASE_CANDIDATE.json','docs/evidence/DEV02_V010_RELEASE_PREPARATION.md','docs/evidence/DEV02_V010_SHA256SUMS.txt','docs/evidence/FINAL_SCOPE_20261207.md'}
def need(ok,code):
    if not ok: raise ValueError(code)
def cmd(*args,cwd=None,token=None):
    env=dict(os.environ)
    if token is not None: env['GH_TOKEN']=token
    p=subprocess.run(args,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=120)
    need(p.returncode==0,'COMMAND_FAILED')
    return p.stdout.strip()
def git(d,*a): return cmd('git','-C',str(d),*a)
def api(repo,path,token,absent=False):
    req=urllib.request.Request('https://api.github.com/repos/'+repo+path,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
    try:
        with urllib.request.urlopen(req,timeout=25) as r: data=json.load(r)
    except urllib.error.HTTPError as e:
        if absent and e.code==404: return None
        raise ValueError('API_HTTP_'+str(e.code)) from None
    need(not absent,'TAG_OR_RELEASE_ALREADY_EXISTS')
    return data
def event_gate(e,env,publish,now):
    p=e.get('pull_request',{})
    need(e.get('repository',{}).get('full_name')==S and p.get('number')==4772 and p.get('state')=='open' and not p.get('draft') and p.get('user',{}).get('login')==OWNER and e.get('sender',{}).get('login')==OWNER,'OWNER_PR')
    need(p.get('base',{}).get('ref')=='main' and p.get('base',{}).get('repo',{}).get('full_name')==S and p.get('head',{}).get('repo',{}).get('full_name')==S and p.get('head',{}).get('ref')==BRANCH,'OWNER_REF')
    need(all(env.get(k)==v for k,v in {'GITHUB_REPOSITORY':S,'GITHUB_ACTOR':OWNER,'GITHUB_TRIGGERING_ACTOR':OWNER,'GITHUB_RUN_ATTEMPT':'1','GITHUB_EVENT_NAME':'pull_request'}.items()),'OWNER_RUN')
    fresh=e.get('action')=='edited' and p.get('title')==GO and e.get('changes',{}).get('title',{}).get('from')==BASE
    if publish:
        need(fresh,'EXPLICIT_GO')
    else:
        need(fresh or (e.get('action') in ('opened','synchronize','reopened') and p.get('title')==BASE),'PROOF_ONLY')
    if fresh:
        delta=(now-dt.datetime.fromisoformat(p['updated_at'].replace('Z','+00:00'))).total_seconds()
        need(0<=delta<=3600,'FRESHNESS')
    return p['head']['sha']
def safe_name(name,tar=False):
    need(isinstance(name,str) and name and not name.startswith('/') and '\\' not in name and ':' not in name and '\x00' not in name,'ARCHIVE_PATH')
    if tar and name=='.': return '.'
    if tar and name.startswith('./'): name=name[2:]
    need(all(p not in ('','.','..') for p in name.split('/')),'ARCHIVE_PATH')
    return name
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def hashes(root):
    need(root.is_dir() and not root.is_symlink() and {p.name for p in root.iterdir()}==set(FILES),'TWO_ONLY')
    for n,(size,sha) in FILES.items():
        p=root/n
        need(p.is_file() and not p.is_symlink() and p.stat().st_size==size and digest(p)==sha,'ORIGINAL_BYTES')
def archives(root):
    hashes(root)
    with tarfile.open(root/'dev-web-starter-v0.1.0.tar.gz','r:gz') as t:
        seen=set(); total=0; controls={}
        for m in t:
            n=safe_name(m.name,True)
            need(n not in seen and (m.isfile() or m.isdir()) and 0<=m.size<=8*1024*1024,'TAR_MEMBER')
            seen.add(n);total+=m.size
            need(len(seen)<=20000 and total<=64*1024*1024,'TAR_LIMIT')
            if n in ('VERSION','VF_ADOPTION.json'):
                need(m.isfile(),'TAR_CONTROL');controls[n]=t.extractfile(m).read()
        need(controls.get('VERSION',b'').strip()==b'0.0.0' and json.loads(controls['VF_ADOPTION.json'])['d02']==ORIG,'STARTER_PROVENANCE')
    with zipfile.ZipFile(root/'dev-web-assets-v0.1.0.zip') as z:
        seen=set();total=0
        for m in z.infolist():
            n=safe_name(m.filename)
            need(n not in seen and not m.is_dir() and stat.S_IFMT(m.external_attr>>16) in (0,stat.S_IFREG) and 0<=m.file_size<=8*1024*1024,'ZIP_MEMBER')
            seen.add(n);total+=m.file_size
            need(len(seen)<=1000 and total<=32*1024*1024,'ZIP_LIMIT')
        need(z.testzip() is None,'ZIP_CRC')
        j=json.loads(z.read('manifest.json'))
        need(j['repository']==R and j['source_commit']==ORIG and set(j['files'])|{'manifest.json'}==seen,'SOURCE_BUNDLE_PROVENANCE')
        for n,m in j['files'].items():
            b=z.read(n);need(len(b)==m['bytes'] and hashlib.sha256(b).hexdigest()==m['sha256'],'SOURCE_MEMBER')
    print('DEV02_ORIGINAL_ARCHIVE_SAFETY_AND_PROVENANCE=PASS')
def proofs(read,write):
    gov=P('private-gov');dev=P('private-dev02');hold=P('private-hold')
    need(git(gov,'rev-parse','HEAD')==GOV and git(gov,'rev-parse','HEAD^{tree}')=='e79829dfa246aef776d1929dbe4b7314e978edc6' and git(gov,'rev-parse','HEAD:CURRENT.md')=='24d425916acb5b26367025028954d2ace89cfd53' and git(gov,'rev-parse','HEAD:governance/release/cases/DEV02_V010_ORIGINAL_ENGINEERING_ASSETS_20261207.md')=='7bcb68709741b85eccc4a98380d9d3ccf503094c','GOV_CASE')
    need(api(G,'/git/ref/heads/main',read)['object']['sha']==GOV,'GOV_LIVE')
    need(git(dev,'rev-parse','HEAD')==SOURCE and git(dev,'show','-s','--format=%P','HEAD').split()==['8d5dbc820e5330d08bba93b591c52ae5fb7c24f2',REVIEW] and git(dev,'rev-parse','HEAD^{tree}')==git(dev,'rev-parse',REVIEW+'^{tree}')==TREE and (dev/'VERSION').read_text().strip()=='0.1.0','FINAL_SOURCE')
    need(git(dev,'rev-parse',ORIG+'^{tree}')==ORIG_TREE and set(git(dev,'diff','--name-only',ORIG,SOURCE).splitlines())==DIFF,'ORIGINAL_DIFF')
    need(api(R,'/git/ref/heads/main',read)['object']['sha']==SOURCE and api(R,'/git/ref/heads/'+HOLD_BRANCH,read)['object']['sha']==HOLD,'LIVE_REFS')
    need(git(hold,'rev-parse','HEAD')==HOLD and git(hold,'rev-parse','HEAD^{tree}')=='a09e02057ff4922752e4a748787f6d5016d689ff' and git(hold,'show','-s','--format=%P','HEAD')==REVIEW and git(hold,'rev-parse',REVIEW+'^{tree}')==TREE,'HOLD_PARENT')
    need(git(hold,'diff','--name-status',REVIEW,HOLD).splitlines()==['A\t'+ROOT+'/'+n for n in sorted(FILES)],'HOLD_TWO_PATHS')
    for n in FILES: need(git(hold,'ls-tree','HEAD','--',ROOT+'/'+n).startswith('100644 blob '),'HOLD_MODE')
    root=hold/ROOT
    archives(root)
    for token in (read,write):
        r=api(R,'',token);need(r['id']==1486356994 and r['private'] is True and r['full_name']==R,'PRIVATE_REPO')
    need(api(R,'',write).get('permissions',{}).get('push') is True,'PUBLISHER_SCOPE')
    api(R,'/git/ref/tags/'+TAG,write,True);api(R,'/releases/tags/'+TAG,write,True)
    print('DEV02_EFFECTIVE_GOV_NORMAL_MERGE_FINAL_TREE_VERSION_PRIVATE_HOLD_AND_PUBLISHER_ABSENCE=PASS')
    return root
def publish(root,read,write):
    hashes(root)
    api(R,'/git/ref/tags/'+TAG,write,True);api(R,'/releases/tags/'+TAG,write,True)
    notes='Private engineering asset library v0.1.0. Final normally merged source '+SOURCE+' tree '+TREE+'. Original build source '+ORIG+' tree '+ORIG_TREE+'; original immutable bytes, not rebuilt on final metadata source. Starter consumer VERSION 0.0.0 remains independent. Complete Starter PHP 8.5 NOT_PROVEN. Private distribution only.\n'+'\n'.join(n+' '+str(v[0])+' bytes SHA256 '+v[1] for n,v in FILES.items())
    cmd('gh','release','create',TAG,*[str(root/n) for n in FILES],'--repo',R,'--target',SOURCE,'--title','VF Web Engineering v0.1.0','--notes',notes,token=write)
    tag=api(R,'/git/ref/tags/'+TAG,write);release=api(R,'/releases/tags/'+TAG,write)
    need(tag['object']['type']=='commit' and tag['object']['sha']==SOURCE and release['tag_name']==TAG and release['target_commitish']==SOURCE and not release['draft'] and not release['prerelease'] and api(R,'',write)['private'] is True,'FORMAL_IDENTITY')
    a={x['name']:x for x in release['assets']};need(len(release['assets'])==2 and set(a)==set(FILES),'RELEASE_TWO_ONLY')
    remote=P(os.environ['RUNNER_TEMP'])/'dev02-remote-verified';remote.mkdir(mode=0o700)
    cmd('gh','release','download',TAG,'--repo',R,'--dir',str(remote),token=write)
    hashes(remote)
    for n,(size,sha) in FILES.items():
        need(a[n]['size']==size and a[n]['state']=='uploaded' and a[n]['digest']=='sha256:'+sha,'RELEASE_REMOTE_DIGEST')
        print('DEV02_RELEASE_ASSET_ID='+str(a[n]['id'])+' '+n+' '+str(size)+' '+sha)
    print('DEV02_RELEASE_ID='+str(release['id']))
    print('DEV02_PRIVATE_TAG_RELEASE_REMOTE_TWO_BYTES=PASS')
def selftest():
    now=dt.datetime.now(dt.timezone.utc)
    env={'GITHUB_REPOSITORY':S,'GITHUB_ACTOR':OWNER,'GITHUB_TRIGGERING_ACTOR':OWNER,'GITHUB_RUN_ATTEMPT':'1','GITHUB_EVENT_NAME':'pull_request'}
    event={'repository':{'full_name':S},'sender':{'login':OWNER},'action':'edited','changes':{'title':{'from':BASE}},'pull_request':{'number':4772,'state':'open','draft':False,'user':{'login':OWNER},'head':{'ref':BRANCH,'repo':{'full_name':S},'sha':'a'*40},'base':{'ref':'main','repo':{'full_name':S}},'title':GO,'updated_at':now.isoformat()}}
    need(event_gate(event,env,True,now)=='a'*40,'POSITIVE')
    def deny(e,v,mode):
        try: event_gate(e,v,mode,now)
        except ValueError: return
        raise ValueError('NEGATIVE_NOT_DENIED')
    for path,value in [(('action',),'synchronize'),(('sender','login'),'other'),(('pull_request','title'),BASE),(('pull_request','number'),4773),(('pull_request','head','ref'),'other'),(('pull_request','head','repo','full_name'),'other/fork'),(('changes','title','from'),'wrong'),(('pull_request','updated_at'),(now-dt.timedelta(hours=2)).isoformat())]:
        e=copy.deepcopy(event);o=e
        for k in path[:-1]: o=o[k]
        o[path[-1]]=value;deny(e,env,True)
    for k in ('GITHUB_ACTOR','GITHUB_TRIGGERING_ACTOR','GITHUB_RUN_ATTEMPT'):
        v=dict(env);v[k]='invalid';deny(event,v,True)
    e=copy.deepcopy(event);e['action']='synchronize';e['pull_request']['title']=BASE
    event_gate(e,env,False,now);deny(e,env,True)
    for n in ('../x','/x','a/../b','a\\b','a//b','a/./b','C:x'):
        try: safe_name(n)
        except ValueError: continue
        raise ValueError('UNSAFE_PATH_ACCEPTED')
    print('DEV02_OWNER_EVENT_AND_ARCHIVE_PATH_DENIAL_CONTROLS=PASS')
def main():
    mode=sys.argv[1];need(mode in ('probe','publish'),'MODE')
    selftest()
    e=json.loads(P(os.environ['GITHUB_EVENT_PATH']).read_text())
    head=event_gate(e,os.environ,mode=='publish',dt.datetime.now(dt.timezone.utc))
    need(git('.','rev-parse','HEAD')==head and git('.','ls-remote','origin','refs/heads/'+BRANCH).split()[0]==head,'CONTROL_HEAD')
    base=git('.','merge-base','HEAD','origin/main')
    need(set(git('.','diff','--name-only',base,'HEAD').splitlines())==CONTROL,'CONTROL_SCOPE')
    read=os.environ['VF_PRIVATE_READ_TOKEN'];write=os.environ['VF_RELEASE_WRITE_TOKEN'];need(read and write,'EXISTING_CAPABILITIES')
    root=proofs(read,write)
    if mode=='publish': publish(root,read,write)
    else: print('DEV02_PREISSUE_ONLY_NO_WRITE=PASS')
if __name__=='__main__':
    try: main()
    except Exception as e:
        print('DEV02_DENIED:'+str(e) if isinstance(e,ValueError) and str(e).isascii() and str(e).replace('_','').isalnum() else 'DEV02_DENIED:CONTROL_FAILURE',file=sys.stderr)
        sys.exit(1)
