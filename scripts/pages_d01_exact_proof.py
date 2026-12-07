"""No-provider proof of the exact original D01 v0.8.4 package.
This is a one-case non-production evidence entry, never a deploy request.
"""
import json
import os
import re
from pathlib import Path
import subprocess
import sys

from scripts.pages_release_admission import checked_site, handoff_manifest, verify_handoff, verify_release_metadata, digest

Q = dict(target="D01", version="0.8.4", source="06bc93750e8e593f5545c822bd2b98a150bd7a65",
         tree="ff7f107739430c557ece48fb27d76126ee6c4013", release="471795722", asset="843790773",
         bytes="809986", sha256="68ec78a20bbadfbbdf965e0ea4f841f99f00c90eea94c1ba9877a7bedec4254c", pr="67")
REPO = "llhzx2018/dev-ui"
STAGE = Path(os.environ["RUNNER_TEMP"]) / "s03-pages-d01-proof"


def gh_call(label, args):
    result = subprocess.run(["gh", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode:
        err = result.stderr.decode("utf-8", errors="replace")
        status = re.search(r"\bHTTP\s+(\d{3})\b", err)
        print("PRIVATE_READ_STAGE=" + label + ";HTTP=" +
              (status.group(1) if status else "UNKNOWN") + ";EXIT=" + str(result.returncode))
        raise ValueError("PRIVATE_READ_STAGE_FAILED")
    print("PRIVATE_READ_STAGE=" + label + ";RESULT=PASS")
    return result.stdout


def gh_json(label, path):
    return json.loads(gh_call(label, ["api", path]))


def download():
    STAGE.mkdir(mode=0o700, exist_ok=False)
    release = STAGE / "release"
    release.mkdir(mode=0o700)
    base = "repos/" + REPO
    q = Q
    verify_release_metadata(q, gh_json("REPO", base), gh_json("TAG", base + "/git/ref/tags/v" + q["version"]),
                   gh_json("SOURCE", base + "/git/commits/" + q["source"]),
                   gh_json("RELEASE", base + "/releases/tags/v" + q["version"]))
    # Separate byte-proof surface only. The previous PR endpoint 403 is terminal;
    # no alternate route, retry or substitution for full production admission.
    print("PRODUCTION_PR_GATE=BLOCKED_HTTP_403;BYTE_PROOF_ONLY=YES")
    cmp = gh_json("ANCESTRY", base + "/compare/" + q["source"] + "...main")
    if cmp.get("status") not in ("ahead", "identical") or cmp.get("merge_base_commit", {}).get("sha") != q["source"]:
        raise ValueError("SOURCE_NOT_MAIN_ANCESTOR")
    gh_call("ORIGINAL_ASSETS", ["release", "download", "v" + q["version"], "--repo", REPO,
                    "--dir", str(release), "--pattern", "vf-ui-site-v0.8.4.zip",
                    "--pattern", "vf-ui-registry-v0.8.4.zip", "--pattern", "SHA256SUMS",
                    "--pattern", "RELEASE_PROVENANCE.json"])
    print("FORMAL_RELEASE_METADATA_AND_ORIGINAL_DOWNLOAD=PASS")


def prove():
    q = Q
    root = STAGE / "site"
    original = STAGE / "release" / "vf-ui-site-v0.8.4.zip"
    files = checked_site(q, original)
    manifest = handoff_manifest(q, files)
    manifest_hash = digest(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode())
    count = verify_handoff(q, root, manifest, manifest_hash)
    print(json.dumps({"exact_original_site_bytes": int(q["bytes"]), "site_sha256": q["sha256"],
                      "static_files": count, "handoff_manifest_sha256": manifest_hash,
                      "source": q["source"], "tree": q["tree"], "public_artifact_uploaded": False,
                      "provider_write": False, "handoff_readback": "PASS"}, sort_keys=True))


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["download"]:
            download()
        elif sys.argv[1:] == ["prove"]:
            prove()
        else:
            raise ValueError("BAD_ACTION")
    except Exception as error:
        print("EXACT_HANDOFF_DENIED:" + type(error).__name__)
        sys.exit(1)
