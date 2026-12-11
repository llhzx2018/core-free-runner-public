"""Pure exact Pages request contract; no YAML or provider dependency."""
from __future__ import annotations

import re
from datetime import datetime
from types import MappingProxyType

REPO = "llhzx2018/system-runner-public"
REPO_ID = 1334918847
OWNER = "llhzx2018"
OWNER_ID = 211045687
TARGETS = {
    "D01": ("llhzx2018/dev-ui", 1480367609, "vf-ui"),
    "W01": ("llhzx2018/site-products", 1482052934, "vf-app"),
}
# Stable logical request identity; only the live numeric repository lookup may
# select an allowed canonical checkout/API name. Never use rename as 403 fallback.
W01_NAMES = frozenset(("llhzx2018/site-products", "llhzx2018/site-web"))

# New site identities are separate from legacy request targets. Merely adding
# an entry here cannot enable any existing deployment or provider workflow.
WEB01_SITES = MappingProxyType({
    "W01_APP": ("app", "vf-app", "app-v", True),
    "W01_DEV": ("dev", "vf-dev", "dev-v", False),
})


def web01_site_binding(target, version):
    require(isinstance(target, str) and target in WEB01_SITES, "WEB01_SITE_TARGET")
    require(isinstance(version, str) and re.fullmatch(
        r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version),
        "WEB01_FORMAL_VERSION")
    site, project, prefix, hourly = WEB01_SITES[target]
    tag = prefix + version
    return {"target": target, "site_id": site, "repository": "llhzx2018/site-web",
            "repository_id": TARGETS["W01"][1], "pages_project": project,
            "tag": tag, "asset_name": "vf-" + site + "-site-" + tag + ".zip",
            "hourly": hourly}


def verified_repository(target, metadata):
    if target in WEB01_SITES:
        expected, repository_id = "llhzx2018/site-web", TARGETS["W01"][1]
    else:
        require(target in TARGETS, "OWNING_TARGET")
        expected, repository_id, _ = TARGETS[target]
    names = W01_NAMES if target == "W01" else frozenset((expected,))
    require(isinstance(metadata, dict) and type(metadata.get("id")) is int
            and metadata["id"] == repository_id and metadata.get("full_name") in names
            and metadata.get("private") is True and metadata.get("default_branch") == "main",
            "OWNING_PRIVATE_IDENTITY")
    return metadata["full_name"]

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

DIRECT_STATIC_REQUEST = re.compile(
    rf"VF-S03-PAGES-V1 TARGET=(W01_APP|W01_DEV) ACTION=(deploy)"
    rf" VERSION=((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))"
    rf" SOURCE=({HEX}) TREE=({HEX}) BYTES=([1-9][0-9]{{0,8}})"
    rf" SHA256=([a-f0-9]{{64}}) HOLD=({HEX}) GOV=({HEX}) OWNING=({HEX})"
    rf" CONTROL=({HEX}) PROJECT_SHA256=([a-f0-9]{{64}})"
)
DIRECT_STATIC_FIELDS = ("target","action","version","source","tree","bytes","sha256",
                        "hold","gov","owning","control","project_sha256")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def owner(user):
    return isinstance(user, dict) and user.get("login") == OWNER and user.get("id") == OWNER_ID


def parse_request(body):
    match = REQUEST.fullmatch(body) if isinstance(body, str) else None
    require(match, "EXACT_REQUEST")
    result = dict(zip(FIELDS, match.groups()))
    # Owner 2026-12-08: DEV01 standalone public Pages write/rollback is retired.
    # Keep TARGETS["D01"] strictly as historical provider identity for prior evidence.
    require(result["target"] != "D01", "DEV01_PUBLIC_PAGES_RETIRED")
    result.update(zip(("repository", "repository_id", "pages_project"), TARGETS[result["target"]]))
    return result


def parse_direct_static_request(body):
    """Exact retained tested static artifact; no Tag/Release/Asset/PR prerequisite."""
    m = DIRECT_STATIC_REQUEST.fullmatch(body) if isinstance(body, str) else None
    require(m is not None, "DIRECT_STATIC_REQUEST")
    q = dict(zip(DIRECT_STATIC_FIELDS, m.groups()))
    q.update(web01_site_binding(q["target"], q["version"]))
    q["delivery_mode"] = "retained-static"
    require(int(q["bytes"]) < 50_000_000, "DIRECT_STATIC_BYTES")
    return q


def parse_deploy_request(body):
    if isinstance(body, str) and " TARGET=W01_" in body and " HOLD=" in body:
        return parse_direct_static_request(body)
    return parse_request(body)


def parse_web01_fixed_request(body):
    """New site namespace is accepted only by the fixed-control router."""
    m = re.fullmatch(r"(VF-S03-PAGES-V1 TARGET=)(W01_APP|W01_DEV)( .+) PROJECT_SHA256=([a-f0-9]{64})(?: FROM_DEPLOYMENT=([a-zA-Z0-9-]{8,80}) FROM_SOURCE=([a-f0-9]{40}) TO_DEPLOYMENT=([a-zA-Z0-9-]{8,80}))?", body)
    require(m is not None, "WEB01_FIXED_REQUEST")
    q = parse_request(m[1] + "W01" + m[3])
    q.update(web01_site_binding(m[2], q["version"]))
    q["project_sha256"] = m[4]
    require((q["action"] == "rollback") == (m[5] is not None), "WEB01_ROLLBACK_BASELINE")
    if q["action"] == "rollback":
        require(m[6] != q["source"] and m[5] != m[7], "WEB01_ROLLBACK_DISTINCT")
        q.update(from_deployment=m[5], from_source=m[6], to_deployment=m[7])
    return q


def validate_event(event, context, live_comment, now, designated_pr, parser=parse_request):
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
    result = parser(comment.get("body"))
    require(context.get("sha") == result["control"] and
            context.get("live_main") == result["control"], "TRUSTED_EXACT_MAIN")
    return result



def parse_probe(body):
    match = re.fullmatch(r"VF-S03-PAGES-READONLY-V1 TARGET=(D01|W01|W01_APP|W01_DEV) CONTROL=([a-f0-9]{40})", body) if isinstance(body, str) else None
    require(match, "EXACT_READONLY_REQUEST")
    require(match[1] != "D01", "DEV01_PUBLIC_PAGES_RETIRED")
    return {"target": match[1], "control": match[2]}
