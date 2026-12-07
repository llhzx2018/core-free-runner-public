"""Credential-free (Cloudflare) immutable-control transport and platform proof.
No production environment, provider calls, arbitrary refs or private inputs.
The proof tag is intentionally NEVER a production allowlist entry.
"""
from __future__ import annotations
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from scripts.pages_contract import OWNER, OWNER_ID, REPO, REPO_ID, owner, require

TAG = "vf-pages-control-proof-v1"
REF = "refs/tags/" + TAG
CANARY = "vf-pages-control-proof-denied-v1"
CANARY_REF = "refs/tags/" + CANARY
RULESET = "VF Pages control proof lock v1"
PROOF_SOURCE = "1d0939db6520c1343a0a6926c7e70a7887a0b331"
PROOF_TREE = "332f37e12761966a0a86570136d371eba2257b1c"
WORKFLOW = "pages-tag-proof.yml"
CONTROL_PR = 4764
BASE = "repos/" + REPO
PREFIX = "VF-S03-TAG-PROOF-V1"
HEX = r"[a-f0-9]{40}"
BOT = "github-actions[bot]"
BOT_ID = 41898282

def require_branch(branch, sha):
    protection = branch.get("protection") or {}
    checks = protection.get("required_status_checks") or {}
    require(branch.get("protected") is True and protection.get("enabled") is True and
            branch.get("commit", {}).get("sha") == sha and checks.get("enforcement_level") == "everyone" and
            "S03 Pages Security Required" in checks.get("contexts", []) and
            any(x.get("context") == "S03 Pages Security Required" and x.get("app_id") == 15368
                for x in checks.get("checks", [])), "REQUIRED_BRANCH_PROTECTION")

def parse(body):
    m = re.fullmatch(rf"{PREFIX} ACTION=(create|prove) CONTROL=({HEX}) TREE=({HEX})", body or "")
    require(m, "EXACT_PROOF_REQUEST")
    return dict(zip(("action", "control", "tree"), m.groups()))

def fresh(comment, now):
    require(owner(comment.get("user")) and comment.get("author_association") == "OWNER", "OWNER_COMMENT")
    require(type(comment.get("id")) is int and comment["id"] > 0, "COMMENT_ID")
    require(comment.get("issue_url") == "https://api.github.com/" + BASE + "/issues/" + str(CONTROL_PR), "CONTROL_PR")
    require(isinstance(comment.get("created_at"), str) and comment["created_at"] == comment.get("updated_at"), "REVOKED_OR_EDITED")
    age = (now - datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))).total_seconds()
    require(0 <= age <= 3600, "STALE")
    return parse(comment.get("body"))

def title(comment_id):
    return PREFIX + " router-" + str(comment_id)

def child_title(comment_id):
    return PREFIX + " tag-" + str(comment_id)

def exact_run(run, run_id, control, event, expected_title, actor, actor_id, ref_name):
    require(run.get("id") == run_id and run.get("head_sha") == control and
            run.get("head_branch") == ref_name and run.get("event") == event and
            run.get("display_title") == expected_title and run.get("run_attempt") == 1 and
            run.get("actor", {}).get("id") == actor_id and run.get("actor", {}).get("login") == actor and
            run.get("triggering_actor", {}).get("id") == actor_id and
            run.get("triggering_actor", {}).get("login") == actor and
            run.get("path", "").split("@")[0] == ".github/workflows/" + WORKFLOW and
            run.get("repository", {}).get("id") == REPO_ID, "EXACT_RUN_IDENTITY")

def single_run(inventory, run_id, expected_title):
    rows = inventory.get("workflow_runs")
    require(isinstance(rows, list) and inventory.get("total_count", 101) <= 100, "RUN_INVENTORY")
    matching = [r for r in rows if r.get("display_title") == expected_title]
    require(len(matching) == 1 and matching[0].get("id") == run_id and matching[0].get("run_attempt") == 1, "REPLAY_OR_DUPLICATE")

def rule_identity(rule):
    require(rule.get("name") == RULESET and rule.get("target") == "tag" and
            rule.get("source_type") == "Repository" and rule.get("source") == REPO and
            rule.get("enforcement") == "active", "TAG_RULESET_INACTIVE")
    refs = rule.get("conditions", {}).get("ref_name", {})
    require(sorted(refs.get("include", [])) == sorted([REF, CANARY_REF]) and refs.get("exclude") == [], "TAG_RULESET_SCOPE")
    require({"creation", "update", "deletion"} <= {x.get("type") for x in rule.get("rules", [])}, "TAG_RULESET_INCOMPLETE")
    # GitHub omits bypass_actors for non-admin readers. Never interpret
    # omission as an empty bypass list. Independent Owner readback is needed.
    if "bypass_actors" in rule:
        require(rule["bypass_actors"] == [], "TAG_RULESET_BYPASS")
        return "NONE"
    return "NOT_VISIBLE"

def actual_tag(obj, control):
    require(obj.get("ref") == REF and obj.get("object", {}).get("type") == "commit" and
            obj.get("object", {}).get("sha") == control, "TAG_SOURCE")

def same_tree(commit, control, tree):
    require(commit.get("sha") == control and commit.get("tree", {}).get("sha") == tree, "CONTROL_TREE")

def call(method, path, data=None):
    # Native job-scoped GITHUB_TOKEN only. Never print raw API output.
    args = ["gh", "api", "--method", method, path]
    if data is not None:
        args += ["--input", "-"]
    p = subprocess.run(args, input=None if data is None else json.dumps(data).encode(),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if p.returncode:
        status = re.search(rb"HTTP (\d{3})", p.stderr)
        code = int(status.group(1)) if status else 0
        body = p.stdout + p.stderr
        rule = bool(re.search(rb"GH013|repository rule violations|cannot (?:create|update|delete) this ref|ref is protected", body, re.I))
        return code, rule, None
    return 200, False, json.loads(p.stdout) if p.stdout.strip() else None

def get(path):
    status, _, data = call("GET", path)
    require(status == 200, "GITHUB_READ_DENIED_" + str(status))
    return data

def require_missing_tag(name):
    status, _, _ = call("GET", BASE + "/git/ref/tags/" + name)
    require(status == 404, "TAG_NOT_ABSENT")

def local_identity(control, tree):
    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()
    require(git("rev-parse", "HEAD") == control and git("rev-parse", "HEAD^{tree}") == tree, "LOCAL_CONTROL")

def inventory(event, created):
    return get(BASE + "/actions/workflows/" + WORKFLOW + "/runs?" +
               urlencode({"event": event, "created": ">=" + created, "per_page": 100}))

def control_pr():
    p = get(BASE + "/pulls/" + str(CONTROL_PR))
    require(p.get("merged") is True and p.get("base", {}).get("ref") == "main" and
            p.get("base", {}).get("repo", {}).get("id") == REPO_ID, "CONTROL_PR_NOT_MERGED")

def current_ruleset():
    rows = get(BASE + "/rulesets?per_page=100")
    require(isinstance(rows, list) and len(rows) < 100, "RULESET_INVENTORY")
    matches = [r for r in rows if r.get("name") == RULESET]
    require(len(matches) == 1 and type(matches[0].get("id")) is int, "TAG_RULESET_MISSING")
    return rule_identity(get(BASE + "/rulesets/" + str(matches[0]["id"])))

def router(action):
    e = os.environ
    require(e.get("GITHUB_REPOSITORY") == REPO and e.get("GITHUB_REPOSITORY_ID") == str(REPO_ID) and
            e.get("GITHUB_EVENT_NAME") == "issue_comment" and e.get("GITHUB_REF") == "refs/heads/main" and
            e.get("GITHUB_ACTOR") == OWNER and e.get("GITHUB_TRIGGERING_ACTOR") == OWNER and
            e.get("GITHUB_RUN_ATTEMPT") == "1" and e.get("GITHUB_WORKFLOW_REF") == REPO + "/.github/workflows/" + WORKFLOW + "@refs/heads/main" and
            e.get("GITHUB_WORKFLOW_SHA") == e.get("GITHUB_SHA"), "ROUTER_CONTEXT")
    event = json.loads(Path(e["GITHUB_EVENT_PATH"]).read_text())
    require(owner(event.get("sender")) and event.get("action") == "created" and
            event.get("issue", {}).get("number") == CONTROL_PR and event["issue"].get("pull_request") and
            event["issue"].get("state") == "closed", "OWNER_EVENT")
    c = event.get("comment", {})
    require(type(c.get("id")) is int and c["id"] > 0, "COMMENT_ID")
    live = get(BASE + "/issues/comments/" + str(c["id"]))
    require(owner(c.get("user")) and all(live.get(k) == c.get(k) for k in ("id", "body", "created_at", "updated_at", "issue_url", "author_association")), "LIVE_COMMENT_DRIFT")
    q = fresh(live, datetime.now(timezone.utc))
    require(q["action"] == action and e["GITHUB_SHA"] == q["control"], "ROUTER_REQUEST")
    require_branch(get(BASE + "/branches/main"), q["control"])
    same_tree(get(BASE + "/git/commits/" + q["control"]), q["control"], q["tree"])
    local_identity(q["control"], q["tree"])
    control_pr()
    run_id = int(e["GITHUB_RUN_ID"])
    exact_run(get(BASE + "/actions/runs/" + str(run_id)), run_id, q["control"], "issue_comment",
              title(c["id"]), OWNER, OWNER_ID, "main")
    single_run(inventory("issue_comment", live["created_at"]), run_id, title(c["id"]))
    return q, live, run_id

def locked_proof_identity():
    actual_tag(get(BASE + "/git/ref/tags/" + TAG), PROOF_SOURCE)
    same_tree(get(BASE + "/git/commits/" + PROOF_SOURCE), PROOF_SOURCE, PROOF_TREE)
    require_missing_tag(CANARY)


def mutation_args(label, source):
    require(re.fullmatch(HEX, source) and source != PROOF_SOURCE, "DISTINCT_REVIEWED_SOURCE")
    # No caller-controlled destination, credential, command or repository.
    # Native short-lived job token is used via gh credential helper, not URL.
    base = ["git", "-c", "credential.helper=", "-c",
            "credential.helper=!gh auth git-credential", "push", "--porcelain"]
    remote = "https://github.com/" + REPO + ".git"
    if label == "CREATE":
        return base + [remote, source + ":" + CANARY_REF]
    if label == "UPDATE":
        return base + ["--force-with-lease=" + REF + ":" + PROOF_SOURCE,
                       remote, source + ":" + REF]
    if label == "DELETE":
        return base + ["--force-with-lease=" + REF + ":" + PROOF_SOURCE, remote, ":" + REF]
    raise ValueError("FIXED_PROOF_OPERATION")


def rule_rejected(returncode, output, label):
    ref = CANARY_REF if label == "CREATE" else REF
    # The Git transport exposes GH013 and the remote rejection for the exact ref.
    # Generic authentication, non-fast-forward, stale lease or HTTP errors
    # alone are never accepted. Do not echo raw remote messages or credentials.
    return (returncode != 0 and ref.encode() in output and
            b"[remote rejected]" in output.lower() and
            re.search(rb"GH013|repository rule violations", output, re.I) is not None)


def verify_platform():
    q, _, _ = router("prove")
    bypass = current_ruleset()
    locked_proof_identity()
    require(q["control"] != PROOF_SOURCE, "DISTINCT_REVIEWED_SOURCE")
    print("REVIEWED_MAIN_ADVANCED=YES;LOCKED_PROOF_TAG_UNCHANGED=PASS")
    for label in ("CREATE", "UPDATE", "DELETE"):
        locked_proof_identity()
        require(current_ruleset() == bypass, "RULESET_DRIFT")
        p = subprocess.run(mutation_args(label, q["control"]), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, check=False, timeout=45)
        # Check actual ref even when transport fails; stop on unexpected changes.
        locked_proof_identity()
        require(rule_rejected(p.returncode, p.stdout + p.stderr, label),
                "PROOF_" + label + "_GIT_RULE_DENIAL_NOT_ESTABLISHED")
        print("TAG_" + label + "_RULE_DENIAL=PASS")
    require(current_ruleset() == bypass, "RULESET_DRIFT")
    print("PROOF_TAG_UNCHANGED=PASS;BYPASS_LIST=" + bypass + ";PROVIDER_WRITE=NO")


def dispatch():
    q, live, run_id = router("prove")
    current_ruleset()
    locked_proof_identity()
    require(q["control"] != PROOF_SOURCE, "DISTINCT_REVIEWED_SOURCE")
    inp = {"comment_id": str(live["id"]), "router_run": str(run_id)}
    # Transport to the existing frozen v1 tag is a genuine dispatch. Its old
    # child must reject a new main-bound request (TAG_REQUEST). This is NOT a
    # positive independent admission or a production-control proof.
    # The second dispatch proves the wrong-ref negative. Neither uses a provider.
    status, _, _ = call("POST", BASE + "/actions/workflows/" + WORKFLOW + "/dispatches",
                       {"ref": TAG, "inputs": {**inp, "negative": "false"}})
    require(status == 200, "TAG_DISPATCH_DENIED_" + str(status))
    status, _, _ = call("POST", BASE + "/actions/workflows/" + WORKFLOW + "/dispatches",
                       {"ref": "main", "inputs": {**inp, "negative": "true"}})
    require(status == 200, "WRONG_REF_FIXTURE_DISPATCH_DENIED_" + str(status))
    print("EXISTING_TAG_TRANSPORT_ACCEPTED=YES;OLD_TAG_ADMISSION_EXPECTED_DENIAL=YES;WRONG_REF_FIXTURE_DISPATCHED=YES;PROVIDER_WRITE=NO")

def child():
    e = os.environ
    require(e.get("GITHUB_EVENT_NAME") == "workflow_dispatch" and
            e.get("GITHUB_REPOSITORY") == REPO and e.get("GITHUB_REPOSITORY_ID") == str(REPO_ID) and
            e.get("GITHUB_REF") == REF and e.get("GITHUB_WORKFLOW_REF") == REPO + "/.github/workflows/" + WORKFLOW + "@" + REF and
            e.get("GITHUB_WORKFLOW_SHA") == e.get("GITHUB_SHA") and e.get("GITHUB_RUN_ATTEMPT") == "1" and
            e.get("GITHUB_ACTOR") == BOT and e.get("GITHUB_TRIGGERING_ACTOR") == BOT, "TAG_CONTEXT")
    inputs = json.loads(Path(e["GITHUB_EVENT_PATH"]).read_text()).get("inputs", {})
    require(set(inputs) == {"comment_id", "router_run", "negative"} and inputs["negative"] == "false" and
            all(re.fullmatch(r"[1-9][0-9]{0,19}", inputs[k]) for k in ("comment_id", "router_run")), "DISPATCH_INPUT")
    comment_id, router_id = int(inputs["comment_id"]), int(inputs["router_run"])
    live = get(BASE + "/issues/comments/" + str(comment_id))
    require(live.get("id") == comment_id, "COMMENT_ID")
    q = fresh(live, datetime.now(timezone.utc))
    require(q["action"] == "prove" and q["control"] == e["GITHUB_SHA"], "TAG_REQUEST")
    require_branch(get(BASE + "/branches/main"), q["control"])
    actual_tag(get(BASE + "/git/ref/tags/" + TAG), q["control"])
    same_tree(get(BASE + "/git/commits/" + q["control"]), q["control"], q["tree"])
    local_identity(q["control"], q["tree"])
    control_pr()
    current_ruleset()
    exact_run(get(BASE + "/actions/runs/" + str(router_id)), router_id, q["control"],
              "issue_comment", title(comment_id), OWNER, OWNER_ID, "main")
    single_run(inventory("issue_comment", live["created_at"]), router_id, title(comment_id))
    jobs = get(BASE + "/actions/runs/" + str(router_id) + "/attempts/1/jobs?per_page=100")
    matching = [j for j in jobs.get("jobs", []) if j.get("name") == "Verify protected proof tag" and j.get("conclusion") == "success"]
    require(len(matching) == 1, "PLATFORM_PROOF_JOB_REQUIRED")
    run_id = int(e["GITHUB_RUN_ID"])
    exact_run(get(BASE + "/actions/runs/" + str(run_id)), run_id, q["control"],
              "workflow_dispatch", child_title(comment_id), BOT, BOT_ID, TAG)
    single_run(inventory("workflow_dispatch", live["created_at"]), run_id, child_title(comment_id))
    latest = get(BASE + "/issues/comments/" + str(comment_id))
    require(fresh(latest, datetime.now(timezone.utc)) == q and all(latest.get(k) == live.get(k) for k in ("id", "body", "created_at", "updated_at")), "REVOKED_OR_EDITED")
    print("IMMUTABLE_TAG_OWNER_DISPATCH=PASS;PROVIDER_WRITE=NO")

if __name__ == "__main__":
    try:
        handlers = {"verify": verify_platform, "dispatch": dispatch, "child": child}
        require(len(sys.argv) == 2 and sys.argv[1] in handlers, "ACTION")
        handlers[sys.argv[1]]()
    except Exception as exc:
        # Only known enum-like validation codes are emitted.
        label = str(exc)
        print("TAG_PROOF_DENIED:" + (label if re.fullmatch(r"[A-Z0-9_]+", label) else type(exc).__name__))
        sys.exit(1)
