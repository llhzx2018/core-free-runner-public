import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from scripts.pages_release_admission import (verify_release, checked_site,
    handoff_manifest, verify_handoff)


class PagesReleaseAdmissionTest(unittest.TestCase):
    def setUp(self):
        self.q = dict(target="D01", version="0.8.4", source="a"*40, tree="b"*40,
                      release="123", asset="456", bytes="789", sha256="c"*64, pr="67")
        self.repo = dict(id=1480367609, full_name="llhzx2018/dev-ui", private=True,
                         default_branch="main")
        self.tag = dict(ref="refs/tags/v0.8.4", object=dict(type="commit", sha=self.q["source"]))
        self.commit = dict(sha=self.q["source"], tree=dict(sha=self.q["tree"]))
        self.release = dict(id=123, tag_name="v0.8.4", target_commitish=self.q["source"],
                            draft=False, prerelease=False, assets=[dict(id=456, state="uploaded",
                            name="vf-ui-site-v0.8.4.zip", size=789, digest="sha256:"+"c"*64)])
        self.pr = dict(number=67, merged=True, merge_commit_sha=self.q["source"],
                       base=dict(ref="main", repo=dict(id=1480367609)))

    def identity(self, **patch):
        args = dict(repo=self.repo, tag=self.tag, commit=self.commit, release=self.release, pr=self.pr)
        args.update(patch)
        return verify_release(self.q, **args)

    def test_exact_formal_identity(self):
        self.assertEqual(self.identity(), "vf-ui-site-v0.8.4.zip")

    def test_wrong_identity(self):
        for key, patch in (("repo", {"id": 1}), ("repo", {"private": False}),
                           ("tag", {"object": {"type": "tag", "sha": "a"*40}}),
                           ("commit", {"tree": {"sha": "c"*40}}), ("release", {"draft": True}),
                           ("release", {"prerelease": True}), ("pr", {"merged": False}),
                           ("pr", {"merge_commit_sha": "c"*40})):
            with self.subTest(key=key, patch=patch), self.assertRaises(ValueError):
                self.identity(**{key: {**getattr(self, key), **patch}})

    def test_duplicate_or_wrong_asset(self):
        for patch in ({"id": 1}, {"size": 1}, {"digest": "sha256:"+"d"*64}, {"state": "new"}):
            r = copy.deepcopy(self.release)
            r["assets"][0].update(patch)
            with self.assertRaises(ValueError):
                self.identity(release=r)
        with self.assertRaises(ValueError):
            self.identity(release={**self.release, "assets": self.release["assets"] * 2})

    def site(self):
        return {"index.html": b"<meta content='noindex,nofollow'>",
                "robots.txt": b"Disallow: /",
                "release.json": json.dumps(dict(version=self.q["version"], tag="v"+self.q["version"],
                    source_commit=self.q["source"], source_tree=self.q["tree"],
                    distribution_status="formal-eligible", artifact_role="compiled-static-showcase",
                    private_site=True)).encode(),
                "assets/app.js": b"/* data fixture */", "assets/app.css": b"/* fixture */"}

    def archive(self, root, files):
        p = root / "site.zip"
        with zipfile.ZipFile(p, "w") as z:
            for name, data in files.items():
                z.writestr(name, data)
        q = {**self.q, "bytes": str(p.stat().st_size),
             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        return p, q

    def test_original_bytes_and_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive, q = self.archive(root, self.site())
            files = checked_site(q, archive)
            manifest = handoff_manifest(q, files)
            digest = hashlib.sha256(json.dumps(manifest, sort_keys=True,
                                               separators=(",", ":")).encode()).hexdigest()
            stage = root / "static"
            for name, content in files.items():
                p = stage / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(content)
            self.assertEqual(verify_handoff(q, stage, manifest, digest), len(files))
            (stage / "assets/app.js").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify_handoff(q, stage, manifest, digest)
            with self.assertRaises(ValueError):
                checked_site({**q, "sha256":"f"*64}, archive)

    def test_denied_zip_entries_and_content(self):
        for name, content in (("../outside", b"x"), ("registry/source.js", b"x"),
                              ("assets/app.js.map", b"x"), ("assets/private-key.js", b"x"),
                              ("assets/leak.js", b"-----BEGIN PRIVATE KEY-----")):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                archive, q = self.archive(Path(tmp), {**self.site(), name: content})
                with self.assertRaises(ValueError):
                    checked_site(q, archive)

    def test_w01_fixed_inventory(self):
        from scripts.pages_release_admission import W01_FILES
        with tempfile.TemporaryDirectory() as tmp:
            archive, q = self.archive(Path(tmp), {name: b"fixture" for name in W01_FILES})
            q.update(target="W01", version="0.4.0")
            self.assertEqual(set(checked_site(q, archive)), W01_FILES)
            with self.assertRaises(ValueError):
                checked_site({**q, "target": "D01"}, archive)

    def test_w01_v050_exact_seventeen_files_and_handoff(self):
        from scripts.pages_release_admission import W01_FILES, W01_FILES_V050, allowed_path
        self.assertEqual(len(W01_FILES), 9)
        self.assertEqual(len(W01_FILES_V050), 17)
        with tempfile.TemporaryDirectory() as tmp:
            data = {name: b"static-safe-v050" for name in W01_FILES_V050}
            archive, q = self.archive(Path(tmp), data)
            q.update(target="W01", version="0.5.0")
            files = checked_site(q, archive)
            self.assertEqual(set(files), W01_FILES_V050)
            for version in ("0.4.0", "0.6.0", "0.8.4"):
                with self.subTest(version=version), self.assertRaises(ValueError):
                    checked_site({**q, "version": version}, archive)
            manifest = handoff_manifest(q, files)
            for name in ("registry.js", "private.txt", "unknown.js", "../escape"):
                self.assertFalse(allowed_path("W01", name, "0.5.0"))
                with self.assertRaises(ValueError):
                    handoff_manifest(q, {**files, name: b"wrong"})
            with self.assertRaises(ValueError):
                handoff_manifest({**q, "version": "0.4.0"}, files)
            checksum = hashlib.sha256(json.dumps(manifest, sort_keys=True,
                                separators=(",", ":")).encode()).hexdigest()
            stage = Path(tmp) / "stage"
            stage.mkdir()
            for name, content in files.items():
                (stage / name).write_bytes(content)
            self.assertEqual(verify_handoff(q, stage, manifest, checksum), 17)
            (stage / "d01-islands.js").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                verify_handoff(q, stage, manifest, checksum)


if __name__ == "__main__":
    unittest.main()
