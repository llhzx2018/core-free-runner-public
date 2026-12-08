"""Temporary read-only proof: unchanged fixed v4 actual adapter, actual deployed App, fixture negatives."""
import contextlib,hashlib,json,os,subprocess,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(".fixed-v4").resolve()))
from scripts import pages_runtime as rt
source=Path(".private-web01").resolve()
root=rt.ROOT
q={"target":"W01_APP","site_id":"app","repository":"llhzx2018/site-web","repository_id":1482052934,"pages_project":"vf-app","version":"0.6.1","source":"3ec1883a8c5b7559e9dedb1078d10c56f1860ac8","tree":"9212c9bea9c116f63c49853872b02eb252edbd07","owning":"51c90e242bd3ebe9ba513cffe126b03338a40a58","release":"473591718","asset":"850015560","bytes":"276999","sha256":"5aac403d2534f9ba513bca31ae973d83f59be12a663347ffdd2d0ea5900b8640","pr":"34"}
def require(ok,label):
    if not ok: raise AssertionError(label)
def git(*args):return subprocess.check_output(["git","-C",str(source),*args],text=True).strip()
require(git("rev-parse","HEAD")==q["owning"] and git("rev-parse","HEAD^{tree}")=="dc1804cb59b6263fcbad3246b35b30fe3082ea37","NEW_SOURCE")
require(git("hash-object","tests/multisite.browser.mjs")=="abf3e7ff361cf881e61f54cd52277a13a0aabf6f","VERIFIER")
require(git("show","-s","--format=%P","HEAD")=="50e37356c57d7b797c5be1ee5b466c81b88c79b4","PARENT")
require(git("diff","--name-only","HEAD^","HEAD")=="tests/multisite.browser.mjs","ONLY_VERIFIER")
old=subprocess.check_output(["git","-C",str(source),"show","HEAD^:tests/multisite.browser.mjs"],text=True)
new=(source/"tests/multisite.browser.mjs").read_text()
oldtail=""" if(online)
   console.log('WEB01_ONLINE_BROWSER=PASS;SITE='+id+';HOST='+expectedHost+';VIEWPORTS=390,768,1440')
 else
   console.log('WEB01_TWO_SITE_BROWSER=PASS;SITE='+id+';VIEWPORTS=390,768,1440;CASES='+checks)
}finally{
  await browser?.close()
  server?.close()
}
"""
newtail="""}finally{
  await browser?.close()
  server?.close()
}
// The fixed control consumes exactly one stdout receipt, only after all
// assertions and cleanup have succeeded. Byte diagnostics stay on stderr.
if(online)
  console.log('WEB01_ONLINE_BROWSER=PASS;SITE='+id+';HOST='+expectedHost+';VIEWPORTS=390,768,1440')
else
  console.log('WEB01_TWO_SITE_BROWSER=PASS;SITE='+id+';VIEWPORTS=390,768,1440;CASES='+checks)
"""
require(old.endswith(oldtail) and new==old[:-len(oldtail)].replace("     console.log('WEB01_ONLINE_BYTES=PASS;","     console.error('WEB01_ONLINE_BYTES=PASS;")+newtail,"ASSERTIONS_UNCHANGED")
print("WEB01_VERIFIER_ONLY_DIFF_AND_ALL_ASSERTIONS_PRESERVED=PASS")
manifest=(root/"handoff/manifest.json").read_bytes()
require(hashlib.sha256(manifest).hexdigest()=="855e579a53bac1e095722179a9123cadb7b1e493691ee7c8a67ec2da5d217bda","HANDOFF_MANIFEST")
os.environ["EXPECTED_MANIFEST"]=hashlib.sha256(manifest).hexdigest()
(root/"request.json").write_text(json.dumps(q))
# No production entrypoint invoked; exact unchanged browser_readback performs the real
# handoff, Git identity, dependency setup, live online browser, and strict stdout check.
rt.browser_readback(source)
print("WEB01_FIXED_V4_ACTUAL_APP_BROWSER_RECEIPT=PASS")
expected="WEB01_ONLINE_BROWSER=PASS;SITE=app;HOST=vf-app.pages.dev;VIEWPORTS=390,768,1440"
real_command=rt.command
# Negative/positive fixtures use the very same subprocess command() and browser_readback()
# receipt comparison; only the browser subprocess output is a fixture, never live-site proof.
def run_fixture(name,stdout,stderr,exitcode,reason=None):
    def route(label,args,cwd=None,env=None):
        if label in {"WEB01_BROWSER_DEPS","WEB01_CHROMIUM"}: return b""
        if label=="WEB01_ONLINE_BROWSER":
            return real_command(label,[sys.executable,"-c","import sys; sys.stdout.write(sys.argv[1]); sys.stderr.write(sys.argv[2]); sys.exit(int(sys.argv[3]))",stdout,stderr,str(exitcode)],cwd=cwd,env=env)
        return real_command(label,args,cwd=cwd,env=env)
    with patch.object(rt,"command",side_effect=route):
        try:
            rt.browser_readback(source)
        except ValueError as exc:
            require(reason is not None and str(exc)==reason,"WRONG_REJECTION")
            print("WEB01_V4_FIXTURE="+name+";REJECTED="+str(exc))
        else:
            require(reason is None,"UNEXPECTED_ACCEPT")
            print("WEB01_V4_FIXTURE="+name+";ACCEPTED=PASS")
run_fixture("single_receipt_with_diagnostic_stderr",expected+"\n","WEB01_ONLINE_BYTES=PASS\n",0)
run_fixture("historic_two_stdout_lines","WEB01_ONLINE_BYTES=PASS\n"+expected+"\n","",0,"WEB01_ONLINE_BROWSER_PROOF")
run_fixture("additional_error_stdout",expected+"\nERROR\n","",0,"WEB01_ONLINE_BROWSER_PROOF")
run_fixture("failed_exit_even_with_success_stdout",expected+"\n","assertion failed\n",1,"WEB01_ONLINE_BROWSER_FAILED")
run_fixture("empty_stdout","","",0,"WEB01_ONLINE_BROWSER_PROOF")
run_fixture("wrong_site_or_host",expected.replace("vf-app.pages.dev","vf-dev.pages.dev")+"\n","",0,"WEB01_ONLINE_BROWSER_PROOF")
# Actual corrected JS negative: wrong host cannot emit a success receipt.
bad=subprocess.run(["node","tests/multisite.browser.mjs","app",str(root/"handoff/site"),"--online","https://ui.lanlihong.com"],cwd=source,capture_output=True)
require(bad.returncode!=0 and not bad.stdout.strip() and b"WEB01_BROWSER_ONLINE_HOST_DENIED" in bad.stderr,"ACTUAL_JS_FAIL_CLOSED")
print("WEB01_ACTUAL_VERIFIER_BAD_HOST_NO_SUCCESS_STDOUT=PASS")
