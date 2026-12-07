#!/usr/bin/env python3
"""S03 Pages PRE-ADOPTION safety gate. No provider calls, no credentials."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import yaml

RESERVED = ("cloudflare-pages-production", "cloudflare_account_id", "cloudflare_api_token")
REPO = "llhzx2018/system-runner-public"
REPO_ID = 1334918847
OWNER = "llhzx2018"
OWNER_ID = 211045687
TARGETS = {
    "D01": ("llhzx2018/dev-ui", 1480367609, "vf-ui"),
    "W01": ("llhzx2018/site-products", 1482052934, "vf-app"),
}
HEX = r"[a-f0-9]{40}"
REQUEST = re.compile(
    rf"VF-S03-PAGES-V1 TARGET=(D01|W01) ACTION=(deploy|rollback)"
    rf" VERSION=((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))"
    rf" SOURCE=({HEX}) TREE=({HEX}) RELEASE=([1-9][0-9]{{0,14}})"
    rf" ASSET=([1-9][0-9]{{0,14}}) BYTES=([1-9][0-9]{{0,8}})"
    rf" SHA256=([a-f0-9]{{64}}) PR=([1-9][0-9]{{0,9}})"
    rf" GOV=({HEX}) OWNING=({HEX}) CONTROL=({HEX})"
)
FIELDS = ("target", "action", "version", "source", "tree", "release", "asset",
          "bytes", "sha256", "pr", "gov", "owning", "control")


class StrictLoader(yaml.BaseLoader):
    """Reject ambiguous mappings instead of silently accepting last-key wins."""


def mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str) or key in result or key == "<<":
            raise ValueError("AMBIGUOUS_YAML_MAPPING")
        result[key] = loader.construct_object(value_node)
    return result


StrictLoader.add_constructor("tag:yaml.org,2002:map", mapping)


def require(condition, label):
    if not condition:
        raise ValueError(label)


def owner(user):
    return isinstance(user, dict) and user.get("login") == OWNER and user.get("id") == OWNER_ID


def parse_request(body):
    match = REQUEST.fullmatch(body) if isinstance(body, str) else None
    require(match, "EXACT_REQUEST")
    result = dict(zip(FIELDS, match.groups()))
    result.update(zip(("repository", "repository_id", "pages_project"), TARGETS[result["target"]]))
    return result


def validate_event(event, context, live_comment, now, designated_pr):
    """Pure admission fixture; caller must independently obtain authoritative live data.
    A successful fixture is NOT deployment authority or proof of platform protection.
    """
    require(context.get("repository") == REPO and context.get("repository_id") == REPO_ID,
            "REPOSITORY")
    require(context.get("event_name") == "issue_comment" and
            context.get("ref") == "refs/heads/main" and context.get("run_attempt") == 1 and
            context.get("actor") == OWNER and context.get("triggering_actor") == OWNER,
            "OWNER_MAIN_SINGLE_ATTEMPT")
    require(owner(event.get("sender")) and event.get("action") == "created", "OWNER_EVENT")
    issue = event.get("issue", {})
    require(isinstance(designated_pr, int) and designated_pr > 0 and
            issue.get("number") == designated_pr and issue.get("pull_request") and
            issue.get("state") == "closed", "DESIGNATED_CONTROL_PR")
    comment = event.get("comment", {})
    require(owner(comment.get("user")) and comment.get("author_association") == "OWNER" and
            isinstance(comment.get("id"), int) and comment["id"] > 0 and
            comment.get("created_at") == comment.get("updated_at"), "OWNER_CREATED_COMMENT")
    require(owner(live_comment.get("user")) and live_comment.get("author_association") == "OWNER" and
            all(live_comment.get(k) == comment.get(k) for k in
                ("id", "body", "created_at", "updated_at")), "LIVE_COMMENT")
    try:
        created = datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))
        age = (now - created).total_seconds()
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ValueError("STALE") from None
    require(0 <= age <= 3600, "STALE")
    result = parse_request(comment.get("body"))
    require(context.get("sha") == result["control"] and
            context.get("live_main") == result["control"], "TRUSTED_EXACT_MAIN")
    return result


def inspect_workflow(path):
    raw = path.read_text(encoding="utf-8")
    data = yaml.load(raw, Loader=StrictLoader)
    require(isinstance(data, dict), "WORKFLOW_MAPPING")
    # Pre-adoption is deliberately LOCKED: no actual workflow can reference
    # the environment or either production credential, even by quoted names.
    failures = ["RESERVED_PAGES_REFERENCE"] if any(x in raw.casefold() for x in RESERVED) else []
    on = data.get("on", {})
    if isinstance(on, str):
        triggers = [on]
    elif isinstance(on, (dict, list)):
        triggers = list(on)
    else:
        raise ValueError("TRIGGER_SHAPE")
    jobs = data.get("jobs", {})
    require(isinstance(jobs, dict), "JOBS_MAPPING")
    for job in jobs.values():
        require(isinstance(job, dict), "JOB_MAPPING")
        if "environment" not in job:
            continue
        env = job["environment"]
        name = env.get("name") if isinstance(env, dict) else env
        # A computed name can select the reserved environment without its literal name.
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_. /-]+", name):
            failures.append("DYNAMIC_OR_UNKNOWN_ENVIRONMENT")
        elif name.casefold() == RESERVED[0]:
            failures.append("RESERVED_PAGES_ENVIRONMENT")
    write_surface = bool(re.search(
        r"(?i)(?:\bcontents\s*:\s*write|\bactions\s*:\s*write|\bwrite-all\b|"
        r"\bgit\s+push\b|VF_RELEASE_WRITE_TOKEN|gh\s+api\b[^\n]*(?:PATCH|PUT|POST))", raw))
    return {"triggers": sorted(triggers), "write_surface_hint": write_surface,
            "failures": sorted(set(failures))}


def audit(root):
    folder = root / ".github/workflows"
    paths = sorted((*folder.glob("*.yml"), *folder.glob("*.yaml")))
    require(paths, "NO_WORKFLOWS")
    records = {}
    for path in paths:
        try:
            records[path.name] = inspect_workflow(path)
        except (OSError, UnicodeError, ValueError, yaml.YAMLError, TypeError):
            # Do not echo YAML, event payloads, exceptions or potential secrets.
            records[path.name] = {"triggers": [], "write_surface_hint": False,
                                  "failures": ["WORKFLOW_PARSE_DENIED"]}
    return {
        "phase": "PRE_ADOPTION_LOCKED",
        "workflow_count": len(paths),
        "trigger_counts": {event: sum(event in x["triggers"] for x in records.values())
                           for event in ("push", "pull_request", "pull_request_target",
                                         "workflow_run", "workflow_call", "issue_comment",
                                         "workflow_dispatch", "schedule", "repository_dispatch")},
        "main_write_surface_review_hints": [name for name, x in records.items() if x["write_surface_hint"]],
        "failures": {name: x["failures"] for name, x in records.items() if x["failures"]},
        "platform_protection": "NOT_PROVEN_BY_STATIC_GATE",
        "provider_permission": "NOT_PROVEN_NO_PROVIDER_CALL",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    result = audit(parser.parse_args().root)
    print(json.dumps(result, sort_keys=True))
    return int(bool(result["failures"]))


if __name__ == "__main__":
    raise SystemExit(main())
