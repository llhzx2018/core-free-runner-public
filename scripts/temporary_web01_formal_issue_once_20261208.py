#!/usr/bin/env python3
"""Single-scope WEB01 Formal Release GO: consume only pre-retained private bytes.

No source build, no Cloudflare, no migration, no old v0.5.0 mutation.
The temporary invoking workflow is closed unmerged after exact verification.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import zipfile

REPO = "llhzx2018/site-web"
REPO_ID = 1482052934
SOURCE = "9712ef2f9a5fe9102a95ba703e13cf46e94eaabc"
TREE = "71b99cc77a244129c0d3d27a1d40876c21f1e50f"
HOLD = "af797f80fb7c4e80f9450be54549d17a42a3d612"
HOLD_TREE = "d5f22fbd2b7cd8f80d72e0c87963e868ea6d61ab"
HOLD_BLOB = "cee3dd4cf6eb6df674e1d9a97dd413f1804960f9"
BUNDLE = "WEB01-9712ef2f-TWO-FORMAL-ORIGINALS-NOT-ISSUED.zip"
BUNDLE_SIZE = 930114
BUNDLE_SHA256 = "ceabab7bf103f10a698905a686cf4a1d3d2c4e3711f00e31d17fb7517f3a7943"
SITES = {
    "app": ("0.6.0", 17, 110213, "9ecec8339e1816912f0daf8f46f0705a079baf5de6711aa6f60aa7c884d243bb"),
    "dev": ("0.1.0", 149, 819853, "159d8353b7a788d222343070f93387f4c16fa3fd9759f1a1b244eb9bbf8eb726"),
}
HOLD_DIR = Path(os.environ.get("WEB01_PRIVATE_HOLD_PATH", ".private-web01-hold"))
WORK_DIR = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "web01-formal-issue-9712"
ASSET_SET = {"site-manifest.json", "RELEASE_PROVENANCE.json", "SHA256SUMS"}


def require(ok, code):
    if not ok:
        raise ValueError("WEB01_FORMAL_DENIED:" + code)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def run(args, label, allow404=False):
    p = subprocess.run(args, capture_output=True, text=True, timeout=120)
    if p.returncode:
        if allow404 and re.search(r"(?:HTTP |status[:=] ?|error: ?)(?:404|Not Found)", p.stderr, re.I):
            return None
        status = re.search(r"(?:HTTP |status[:=] ?)([0-9]{3})", p.stderr)
        raise ValueError("WEB01_FORMAL_DENIED:" + label + "_" +
                         ("HTTP_" + status[1] if status else "COMMAND_ERROR"))
    return p.stdout


def git(*args):
    return run(["git", "-C", str(HOLD_DIR), *args], "GIT").strip()


def api(path, method="GET", body=None, allow404=False):
    cmd = ["gh", "api"]
    if method != "GET":
        cmd.extend(["-X", method])
    cmd.append(path)
    if body is not None:
        p = WORK_DIR / ("api-input-" + str(os.getpid()) + ".json")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(body, separators=(",", ":")), encoding="utf-8")
        p.chmod(0o600)
        cmd.extend(["--input", str(p)])
    try:
        out = run(cmd, "GITHUB_API", allow404)
        return json.loads(out) if out is not None else None
    finally:
        if body is not None:
            p.unlink(missing_ok=True)


def check_repo_and_source():
    require(api("repos/" + REPO)["id"] == REPO_ID, "REPOSITORY_ID")
    details = api("repos/" + REPO)
    require(details["full_name"] == REPO and details["private"] is True
            and details["default_branch"] == "main", "PRIVATE_REPOSITORY")
    commit = api("repos/" + REPO + "/git/commits/" + SOURCE)
    require(commit.get("sha") == SOURCE and commit["tree"]["sha"] == TREE, "SOURCE_TREE")
    baseline = api("repos/" + REPO + "/releases/tags/v0.5.0")
    require(baseline.get("id") == 471969171 and baseline.get("draft") is False
            and any(x.get("id") == 844506683 and
                    x.get("name") == "vf-app-site-v0.5.0.zip" and
                    x.get("size") == 773934 for x in baseline["assets"]),
            "HISTORICAL_050_UNCHANGED")
    print("WEB01_RELEASE_REPOSITORY_SOURCE_BASELINE=PASS")


def check_hold():
    require(HOLD_DIR.is_dir() and not HOLD_DIR.is_symlink(), "HOLD_CHECKOUT")
    require(git("rev-parse", "HEAD") == HOLD, "HOLD_HEAD")
    require(git("rev-parse", "HEAD^{tree}") == HOLD_TREE, "HOLD_TREE")
    require(git("show", "-s", "--format=%P", "HEAD") == SOURCE, "HOLD_SOLE_PARENT")
    require(git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD") == BUNDLE, "HOLD_SINGLE_FILE")
    require(git("hash-object", BUNDLE) == HOLD_BLOB, "HOLD_BLOB")
    blob = HOLD_DIR / BUNDLE
    require(blob.is_file() and not blob.is_symlink(), "HOLD_BLOB_FILE")
    raw = blob.read_bytes()
    require(len(raw) == BUNDLE_SIZE and digest(raw) == BUNDLE_SHA256, "HOLD_BYTES")
    require(not git("status", "--porcelain", "--untracked-files=no"), "HOLD_DIRTY")
    return raw


def regular_zip(z, names):
    infos = z.infolist()
    require(len(infos) == len(names) == len(set(names)), "ZIP_DUPLICATES")
    for info in infos:
        path = PurePosixPath(info.filename)
        require(info.filename and not info.is_dir() and not info.filename.startswith("/")
                and "\\" not in info.filename and ".." not in path.parts
                and info.file_size <= 5_000_000
                and not stat.S_ISLNK(info.external_attr >> 16),
                "ZIP_ENTRY")
    require(z.testzip() is None, "ZIP_CRC")


def verify_original_and_stage(raw):
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.chmod(0o700)
    with zipfile.ZipFile(HOLD_DIR / BUNDLE) as outer:
        expect = {"HANDOFF.json"}
        for site, (version, _, _, _) in SITES.items():
            expect.update({site + "/" + n for n in
                           {"vf-" + site + "-site-" + site + "-v" + version + ".zip", *ASSET_SET}})
        require(set(outer.namelist()) == expect, "OUTER_FILE_SET")
        regular_zip(outer, list(outer.namelist()))
        handoff = json.loads(outer.read("HANDOFF.json"))
        require(handoff["schema"] == "vf.web.formal-original-handoff/1" and
                handoff["status"] == "formal-eligible-not-issued" and
                handoff["repository"] == REPO and handoff["repository_id"] == REPO_ID and
                handoff["source"] == SOURCE and handoff["tree"] == TREE, "HANDOFF_IDENTITY")
        require(set(handoff["versions"]) == set(SITES) and
                set(handoff["files"]) == expect - {"HANDOFF.json"}, "HANDOFF_INVENTORY")
        for name in expect - {"HANDOFF.json"}:
            b = outer.read(name)
            require(handoff["files"][name] == {"bytes": len(b), "sha256": digest(b)},
                    "HANDOFF_ENTRY_HASH")
        for site, (version, files_count, archive_size, archive_sha) in SITES.items():
            folder = WORK_DIR / site
            folder.mkdir(mode=0o700)
            tag = site + "-v" + version
            zipname = "vf-" + site + "-site-" + tag + ".zip"
            origin = outer.read(site + "/" + zipname)
            require(len(origin) == archive_size and digest(origin) == archive_sha,
                    "ORIGINAL_SITE_ARCHIVE")
            rec = handoff["versions"][site]
            require(rec == {"version": version, "tag": tag, "file_count": files_count,
                            "asset_name": zipname, "bytes": archive_size, "sha256": archive_sha},
                    "HANDOFF_SITE_RECEIPT")
            manifest = json.loads(outer.read(site + "/site-manifest.json"))
            provenance = json.loads(outer.read(site + "/RELEASE_PROVENANCE.json"))
            require(manifest["schema"] == "vf.web.candidate-public/1" and
                    manifest["status"] == "candidate" and
                    manifest["version"] == version and manifest["site_id"] == site and
                    manifest["bytes"] == archive_size and
                    manifest["file_count"] == files_count and
                    manifest["sha256"] == archive_sha, "MANIFEST")
            require(provenance["schema"] == "vf.web.formal-source/1" and
                    provenance["repository"] == REPO and
                    provenance["repository_id"] == REPO_ID and
                    provenance["status"] == "formal-eligible-not-issued" and
                    provenance["version"] == version and provenance["tag"] == tag and
                    provenance["site_id"] == site and
                    provenance["source"] == SOURCE and provenance["tree"] == TREE and
                    provenance["asset_name"] == zipname and
                    provenance["asset_bytes"] == archive_size and
                    provenance["asset_sha256"] == archive_sha and
                    provenance["pages_project"] == "vf-" + site and
                    provenance["release_id"] is None and provenance["asset_id"] is None,
                    "PROVENANCE")
            with zipfile.ZipFile(folder / "_memory_does_not_exist.zip", "w") as _unused:
                pass
            (folder / "_memory_does_not_exist.zip").unlink()
            from io import BytesIO
            with zipfile.ZipFile(BytesIO(origin)) as zipped:
                names = zipped.namelist()
                regular_zip(zipped, names)
                require(len(names) == files_count and set(names) == set(manifest["files"]),
                        "SITE_FILE_SET")
                for name in names:
                    b = zipped.read(name)
                    require(manifest["files"][name] == {"bytes": len(b), "sha256": digest(b)},
                            "SITE_FILE_HASH")
                if site == "dev":
                    obj = json.loads(zipped.read("release.json"))
                    require(obj.get("status") == "formal-eligible" and
                            obj.get("site_id") == site and obj.get("version") == version
                            and "catalog.json" not in names, "DEV_FORMAL_IDENTITY")
                else:
                    require("catalog.json" in names and "release.json" not in names and
                            files_count == 17, "APP_FORMAL_IDENTITY")
            names = {zipname, *ASSET_SET}
            for asset in names:
                b = outer.read(site + "/" + asset)
                p = folder / asset
                p.write_bytes(b)
                p.chmod(0o600)
            sums = (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            expected_sums = {
                digest((folder / name).read_bytes()) + "  " + name
                for name in names - {"SHA256SUMS"}
            }
            require(set(sums) == expected_sums and len(sums) == 3, "SIDECAR_SUMS")
            print("WEB01_EXACT_FORMAL_ORIGINAL=PASS;SITE=" + site +
                  ";TAG=" + tag + ";BYTES=" + str(archive_size) + ";SHA256=" + archive_sha)


def stage():
    check_repo_and_source()
    raw = check_hold()
    verify_original_and_stage(raw)
    print("WEB01_EXACT_SOURCE_PRIVATE_HOLD_AND_8_ASSETS=PASS")


def make_tag(tag):
    existing = api("repos/" + REPO + "/git/ref/tags/" + tag, allow404=True)
    if existing is None:
        created = api("repos/" + REPO + "/git/refs", "POST",
                      {"ref": "refs/tags/" + tag, "sha": SOURCE})
        require(created["ref"] == "refs/tags/" + tag and
                created["object"].get("sha") == SOURCE and
                created["object"].get("type") == "commit", "CREATE_TAG")
    got = api("repos/" + REPO + "/git/ref/tags/" + tag)
    require(got["ref"] == "refs/tags/" + tag and
            got["object"].get("type") == "commit" and
            got["object"].get("sha") == SOURCE, "TAG_IMMUTABLE_SOURCE")
    print("WEB01_EXACT_OFFICIAL_TAG=PASS;TAG=" + tag + ";SOURCE=" + SOURCE)


def asset_paths(site):
    version = SITES[site][0]
    folder = WORK_DIR / site
    return [folder / ("vf-" + site + "-site-" + site + "-v" + version + ".zip"),
            *(folder / n for n in sorted(ASSET_SET))]


def verify_existing_assets(release, site):
    expected = {p.name for p in asset_paths(site)}
    assets = {x["name"]: x for x in release.get("assets", [])}
    require(set(assets) <= expected and len(assets) == len(release.get("assets", [])),
            "RELEASE_ASSET_UNEXPECTED")
    present = [p for p in asset_paths(site) if p.name in assets]
    if present:
        site_tmp = WORK_DIR / "existing-asset-readback" / site
        site_tmp.mkdir(parents=True, exist_ok=True)
        for p in present:
            run(["gh", "release", "download", site + "-v" + SITES[site][0],
                 "--repo", REPO, "--dir", str(site_tmp), "--pattern", p.name],
                "EXISTING_RELEASE_ASSET_READ")
            downloaded = site_tmp / p.name
            require(downloaded.is_file() and downloaded.read_bytes() == p.read_bytes()
                    and assets[p.name]["size"] == p.stat().st_size,
                    "EXISTING_RELEASE_ASSET_BYTES")
    return [p for p in asset_paths(site) if p.name not in assets]


def issue(site):
    version = SITES[site][0]
    tag = site + "-v" + version
    check_repo_and_source()
    require((WORK_DIR / site / "SHA256SUMS").is_file(), "STAGE_REQUIRED")
    make_tag(tag)
    release = api("repos/" + REPO + "/releases/tags/" + tag, allow404=True)
    if release is None:
        notes_path = WORK_DIR / (site + "-notes.txt")
        notes_path.write_text(
            "VF " + ("App" if site == "app" else "Dev") +
            " " + version + " · Owner-approved independent Private Static Release\n\n" +
            "Source: " + SOURCE + "\nTree: " + TREE + "\n" +
            "Original immutable ZIP and sidecars preserved, no rebuild.\n" +
            "No Cloudflare Pages deployment, rollback or hourly sync authorized by this Release.\n",
            encoding="utf-8")
        notes_path.chmod(0o600)
        run(["gh", "release", "create", tag, *map(str, asset_paths(site)),
             "--repo", REPO, "--verify-tag", "--title",
             "VF " + ("App" if site == "app" else "Dev") + " v" + version,
             "--notes-file", str(notes_path), "--latest=false"],
            "CREATE_PRIVATE_RELEASE")
    else:
        require(release.get("tag_name") == tag and
                release.get("draft") is False and release.get("prerelease") is False,
                "EXISTING_RELEASE_IDENTITY")
        missing = verify_existing_assets(release, site)
        if missing:
            run(["gh", "release", "upload", tag, *map(str, missing), "--repo", REPO],
                "UPLOAD_MISSING_FORMAL_ORIGINALS")
    print("WEB01_FORMAL_ISSUE_REQUEST_COMPLETED;SITE=" + site + ";TAG=" + tag)


def readback(site):
    version, count, size, expected_sha = SITES[site]
    tag = site + "-v" + version
    check_repo_and_source()
    make_tag_read_only(tag)
    release = api("repos/" + REPO + "/releases/tags/" + tag)
    require(release.get("id", 0) > 0 and release.get("tag_name") == tag and
            release.get("draft") is False and release.get("prerelease") is False,
            "RELEASE_METADATA")
    require(release.get("target_commitish") in ("main", SOURCE),
            "RELEASE_TARGET_COMMITISH")
    assets = release["assets"]
    expected_paths = asset_paths(site)
    require(len(assets) == len(expected_paths) == 4 and
            {x["name"] for x in assets} == {p.name for p in expected_paths},
            "OFFICIAL_ASSET_COUNT")
    directory = WORK_DIR / "official-readback" / site
    directory.mkdir(parents=True, exist_ok=True)
    run(["gh", "release", "download", tag, "--repo", REPO, "--dir", str(directory)],
        "REMOTE_OFFICIAL_ASSETS_DOWNLOAD")
    require({x.name for x in directory.iterdir()} == {p.name for p in expected_paths},
            "OFFICIAL_DOWNLOAD_FILE_SET")
    results = []
    for asset in sorted(assets, key=lambda a: a["name"]):
        p = directory / asset["name"]
        original = (WORK_DIR / site / asset["name"]).read_bytes()
        fetched = p.read_bytes()
        require(fetched == original and asset["size"] == len(fetched)
                and isinstance(asset.get("id"), int) and asset["id"] > 0,
                "REMOTE_ASSET_ID_BYTES")
        if asset["name"].endswith(".zip"):
            require(len(fetched) == size and digest(fetched) == expected_sha,
                    "REMOTE_SITE_ZIP_SHA256")
        if asset.get("digest"):
            require(asset["digest"] == "sha256:" + digest(fetched),
                    "REMOTE_PROVIDER_ASSET_DIGEST")
        results.append({"asset_name": asset["name"],
                        "asset_id": asset["id"], "bytes": len(fetched),
                        "sha256": digest(fetched)})
    print("WEB01_FORMAL_RELEASE_REMOTE=PASS;SITE=" + site + ";TAG=" + tag +
          ";SOURCE=" + SOURCE + ";TREE=" + TREE +
          ";RELEASE_ID=" + str(release["id"]) +
          ";ASSETS=" + json.dumps(results, separators=(",", ":"), sort_keys=True))
    return {"site": site, "version": version, "tag": tag,
            "release_id": release["id"], "source": SOURCE, "tree": TREE,
            "assets": results}


def make_tag_read_only(tag):
    obj = api("repos/" + REPO + "/git/ref/tags/" + tag)
    require(obj["ref"] == "refs/tags/" + tag and
            obj["object"]["sha"] == SOURCE and obj["object"]["type"] == "commit",
            "REMOTE_TAG_SOURCE")


def verify():
    stage()
    # Fail before the first write if a Tag/Release already exists for another source.
    for site in SITES:
        tag = site + "-v" + SITES[site][0]
        ref = api("repos/" + REPO + "/git/ref/tags/" + tag, allow404=True)
        if ref is not None:
            require(ref["object"]["sha"] == SOURCE and ref["object"]["type"] == "commit",
                    "PREEXISTING_TAG_WRONG_SOURCE")
        rel = api("repos/" + REPO + "/releases/tags/" + tag, allow404=True)
        if rel is not None:
            require(ref is not None and rel["draft"] is False and
                    rel["tag_name"] == tag, "PREEXISTING_RELEASE_WRONG_TAG")
    print("WEB01_FORMAL_ALL_PREWRITE_GATES=PASS")


def main():
    phase = sys.argv[1] if len(sys.argv) == 2 else ""
    require(phase in {"verify", "issue-app", "issue-dev", "readback"}, "PHASE")
    if phase == "verify":
        verify()
    elif phase.startswith("issue-"):
        site = phase.removeprefix("issue-")
        require(site in SITES, "SITE")
        issue(site)
    else:
        results = [readback(site) for site in SITES]
        receipt = WORK_DIR / "official-remote-result-private.json"
        receipt.write_text(json.dumps({"schema": "vf.web.formal-verified/1",
                                       "repository": REPO, "repository_id": REPO_ID,
                                       "source": SOURCE, "tree": TREE,
                                       "releases": results}, indent=2, sort_keys=True) + "\n")
        receipt.chmod(0o600)
        print("WEB01_BOTH_FORMAL_RELEASES_OFFICIAL_REMOTE=PASS")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, RuntimeError, zipfile.BadZipFile,
            subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
        print("WEB01_FORMAL_ISSUANCE_STOP=" + re.sub(r"[^A-Z0-9_:]", "", str(exc).upper())[:140],
              file=sys.stderr)
        sys.exit(1)
