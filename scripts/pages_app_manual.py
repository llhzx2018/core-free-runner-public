"""Owner-click APP admission only. Existing v5 producer/provider functions are reused.

The new protected tag is not v5 and cannot deploy a new template, target DEV,
or accept a historical schedule/comment. The v5 core marker stays independent.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from scripts import pages_fixed_control as fixed
from scripts import pages_runtime as runtime
from scripts.pages_contract import require, owner, web01_site_binding

TITLE = "VF App manual sync"
TARGET = "W01_APP"

def router_record(run_id, now):
    row = runtime.gh(fixed.BASE+"/actions/runs/"+str(run_id))
    fixed.run_identity(row, run_id, "workflow_dispatch", "main", TITLE,
                       fixed.OWNER, fixed.OWNER_ID, workflow=fixed.MANUAL_WORKFLOW)
    require(row.get("status") in ("in_progress","completed") and
            (row.get("status")!="completed" or row.get("conclusion")=="success"),"MANUAL_ROUTER_OUTCOME")
    return row, fixed.schedule_age(row, now)

def validate_manual_inputs(inputs):
    require(isinstance(inputs,dict) and set(inputs)=={"comment_id","router_run","kind","target"} and
            inputs["comment_id"]=="0" and inputs["kind"]=="sync" and inputs["target"]==TARGET and
            isinstance(inputs["router_run"],str) and re.fullmatch(r"[1-9][0-9]{0,19}",inputs["router_run"]),
            "MANUAL_INPUT")
    return int(inputs["router_run"])

def child_title(run_id):
    return fixed.PREFIX+" sync "+TARGET+" manual-"+str(run_id)

def marker(q):
    require(q.get("target")==TARGET and type(q.get("fixed_manual")) is int and q["fixed_manual"]>0 and
            q.get("control")==fixed.V5_SOURCE and
            all(isinstance(q.get(k),str) and re.fullmatch(fixed.HEX,q[k]) for k in ("manual_control","manual_tree")),
            "MANUAL_SCOPE")
    return "S03_WEB01_APP_MANUAL_CONTROL="+q["manual_control"]+":"+q["manual_tree"]

def manual_authority(q,*documents):
    expected=marker(q)
    require(len(documents)==3 and all(
        [l for l in doc.splitlines() if l.startswith("S03_WEB01_APP_MANUAL_CONTROL=")]==[expected]
        and "S03_WEB01_APP_MANUAL_ACTIVE=YES" in doc.splitlines()
        for doc in documents),"MANUAL_AUTHORITY_NOT_ADOPTED")

def router():
    e=fixed.context("workflow_dispatch","refs/heads/main",fixed.OWNER,workflow=fixed.MANUAL_WORKFLOW)
    event=json.loads(Path(e["GITHUB_EVENT_PATH"]).read_text())
    require(owner(event.get("sender")) and event.get("ref") in ("main","refs/heads/main") and
            event.get("inputs") in (None,{}),"MANUAL_OWNER_EVENT")
    run=int(e["GITHUB_RUN_ID"])
    row,stamp=router_record(run,datetime.now(timezone.utc))
    require(row["head_sha"]==e["GITHUB_SHA"],"MANUAL_ROUTER_SOURCE")
    runtime.require_branch(runtime.gh(fixed.BASE+"/branches/main"),e["GITHUB_SHA"])
    tag=runtime.gh(fixed.BASE+"/git/ref/tags/"+fixed.MANUAL_TAG)
    control=tag.get("object",{}).get("sha")
    require(isinstance(control,str) and re.fullmatch(fixed.HEX,control),"MANUAL_CONTROL")
    fixed.control_identity(control,fixed.MANUAL_TAG)
    runtime.require_ancestor(fixed.REPO,control,row["head_sha"])
    fixed.no_active_writer(manual_router_id=run)
    fixed.dispatch_native({"ref":fixed.MANUAL_TAG,"inputs":{"comment_id":"0","router_run":str(run),"kind":"sync","target":TARGET}})

def manual_child():
    e=fixed.context("workflow_dispatch",fixed.MANUAL_REF,fixed.BOT)
    inputs=json.loads(Path(e["GITHUB_EVENT_PATH"]).read_text()).get("inputs")
    router_id=validate_manual_inputs(inputs)
    manual_control=e["GITHUB_SHA"]
    manual_tree=fixed.control_identity(manual_control,fixed.MANUAL_TAG)
    require(runtime.command("MANUAL_LOCAL_TREE",["git","rev-parse","HEAD^{tree}"]).decode().strip()==manual_tree,
            "MANUAL_LOCAL_TREE")
    row,stamp=router_record(router_id,datetime.now(timezone.utc))
    runtime.require_ancestor(fixed.REPO,manual_control,row["head_sha"])
    run=int(e["GITHUB_RUN_ID"])
    title=child_title(router_id)
    fixed.run_identity(runtime.gh(fixed.BASE+"/actions/runs/"+str(run)),run,"workflow_dispatch",
                       fixed.MANUAL_TAG,title,fixed.BOT,fixed.BOT_ID,manual_control)
    rows=fixed.inventory("workflow_dispatch",stamp)
    require(rows.get("total_count")==len(rows.get("workflow_runs",[])),"MANUAL_CHILD_INVENTORY")
    fixed.unique(rows,run,title)
    core_tree=fixed.control_identity(fixed.V5_SOURCE)
    b=web01_site_binding(TARGET,"0.0.0")
    q={k:b[k] for k in ("site_id","repository","repository_id","pages_project")}
    q.update(target=TARGET,control=fixed.V5_SOURCE,fixed_manual=router_id,
             manual_control=manual_control,manual_tree=manual_tree)
    print("APP_MANUAL_OWNER_RUN_BOUND=PASS;ROUTER="+str(router_id))
    return "sync",q,core_tree,0

if __name__=="__main__":
    try:
        router()
    except Exception as exc:
        label=str(exc)
        print("APP_MANUAL_DENIED:"+(label if re.fullmatch(r"[A-Z0-9_]+",label) else type(exc).__name__))
        raise SystemExit(1)
