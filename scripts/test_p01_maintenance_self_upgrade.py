#!/usr/bin/env python3
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile
from types import SimpleNamespace

P=Path(__file__).with_name("p01-maintenance-release.py")
spec=importlib.util.spec_from_file_location("p01_maintenance",P)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
H="a"*40
OLD=b"old"
NEW=b"new"
UP="app/UpdateManager.php"


def review():
    return dict(schema="p01-reviewed-updater-self-upgrade/v1",source_version="1.2.3",
                version="1.2.4",source=H,source_tree="b"*40,target_sha="c"*40,
                target_tree="d"*40,release_id=1,full=dict(id=2,bytes=100,sha256="e"*64),
                update=dict(id=3,bytes=101,sha256="f"*64),changes={UP:m.git_blob(NEW)})


def zipped(name, raw):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z: z.writestr(name,raw)
    return out.getvalue()


class BuilderSafety(unittest.TestCase):
    def test_review_and_scope(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"review.json";q=review()
            f.write_text(json.dumps(q));self.assertEqual(m.reviewed_inputs(f),q)
            for changes in ({"migrations/1.php":H},{"app/bootstrap.php":H},
                            {"app/AtomicRuntimeCache.php":H},{"app/CoreUpdates/GitHubMajorReleaseMethods.php":H},
                            {"../private/token":H},{UP:None},{UP:"bad"},{}):
                f.write_text(json.dumps(dict(q,changes=changes)))
                with self.assertRaises(SystemExit):m.reviewed_inputs(f)
            for field,value in (("source","bad"),("release_id",True),("full",dict(q["full"],bytes=True)),("target_sha",q["source"])):
                f.write_text(json.dumps(dict(q,**{field:value})))
                with self.assertRaises(SystemExit):m.reviewed_inputs(f)
            f.write_text('{"schema":"a","schema":"b"}')
            with self.assertRaises(SystemExit):m.reviewed_inputs(f)

    def test_archive_and_digest(self):
        data=zipped("app/safe.php",b"ok")
        self.assertEqual(m.archive_files(data)["app/safe.php"],b"ok")
        for path in ("../escape","/absolute","app/.runtime.php","data/private/token",
                     "x.sqlite","a\\b","a//b","x/"):
            with self.subTest(path=path),self.assertRaises(SystemExit):
                m.archive_files(zipped(path,b"bad"))
        f=io.BytesIO()
        with zipfile.ZipFile(f,"w") as z:
            entry=zipfile.ZipInfo("link");entry.create_system=3;entry.external_attr=0o120777<<16
            z.writestr(entry,"target")
        with self.assertRaises(SystemExit):m.archive_files(f.getvalue())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"original.zip";p.write_bytes(data);a=dict(bytes=len(data),sha256=m.sha(data))
            self.assertEqual(m.checked_archive(p,a),data)
            with self.assertRaises(SystemExit):m.checked_archive(p,dict(a,sha256="0"*64))

    def test_ordinary_refuses_new_updater_paths(self):
        for name in m.SELF_UPGRADE_PATHS | {"app/CoreUpdates/FutureTransport.php","app/AtomicRuntimeCache.php"}:
            self.assertEqual(m.ordinary_updater_changes({}, {name:NEW}),[name])
            self.assertEqual(m.ordinary_updater_changes({name:OLD},{name:NEW}),[name])
            self.assertEqual(m.ordinary_updater_changes({name:OLD},{}),[name])
        self.assertEqual(m.ordinary_updater_changes({"app/View.php":OLD},{"app/View.php":NEW}),[])

    def test_installed_delta(self):
        q=review()
        src={UP:OLD,"VERSION.txt":b"1.2.3","app/bootstrap.php":b"v1",
             "migrations/a.php":b"fixed","app/Auth.php":b"protected","release-manifest.json":b"generated"}
        dst=dict(src,**{UP:NEW,"VERSION.txt":b"1.2.4","app/bootstrap.php":b"v2","release-manifest.json":b"tracked"})
        blobs=lambda rows:{k:m.git_blob(v) for k,v in rows.items()}
        before,after=blobs(src),blobs(dst)
        m.validate_runtime_delta(q,src,dst,before,after)
        for name in ("migrations/a.php","app/Auth.php","app/AtomicRuntimeCache.php","app/CoreUpdates/Unexpected.php"):
            with self.assertRaises(SystemExit):m.validate_runtime_delta(q,src,dict(dst,**{name:b"unsafe"}),before,after)
        with self.assertRaises(SystemExit):m.validate_runtime_delta(q,src,dict(dst,**{UP:b"tampered"}),before,after)
        with self.assertRaises(SystemExit):m.validate_runtime_delta(q,dict(src,**{UP:b"tampered"}),dst,before,after)

    def test_exact_git_source_and_same_version_denial(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def run(*a):return subprocess.check_output(["git","-C",str(root),*a],stderr=subprocess.DEVNULL).decode().strip()
            run("init","-q");run("config","user.name","fixture");run("config","user.email","fixture@example.invalid")
            src=root/"src";(src/"app").mkdir(parents=True)
            (root/"VERSION").write_text("1.2.3\n");(src/"VERSION.txt").write_text("1.2.3\n")
            (src/"app/bootstrap.php").write_text("define('VF_VERSION', '1.2.3');\n");(src/UP).write_bytes(OLD)
            run("add",".");run("commit","-qm","source")
            q=review();q.update(source=run("rev-parse","HEAD"),source_tree=run("rev-parse","HEAD^{tree}"))
            (src/UP).write_bytes(NEW);run("add",".");run("commit","-qm","same-version transport")
            q.update(version="1.2.3",target_sha=run("rev-parse","HEAD"),target_tree=run("rev-parse","HEAD^{tree}"))
            args=SimpleNamespace(**{k:q[k] for k in ("version","source_version","target_sha","target_tree")},inspect_only=True)
            m.reviewed_source(args,q,src,m.collect(src));args.inspect_only=False
            with self.assertRaisesRegex(SystemExit,"distinct newer version"):m.reviewed_source(args,q,src,m.collect(src))
            (root/"VERSION").write_text("1.2.4\n");(src/"VERSION.txt").write_text("1.2.4\n")
            (src/"app/bootstrap.php").write_text("define('VF_VERSION', '1.2.4');\n")
            run("add",".");run("commit","-qm","versioned fixture")
            q.update(version="1.2.4",target_sha=run("rev-parse","HEAD"),target_tree=run("rev-parse","HEAD^{tree}"))
            args=SimpleNamespace(**{k:q[k] for k in ("version","source_version","target_sha","target_tree")},inspect_only=False)
            m.reviewed_source(args,q,src,m.collect(src));(src/"app/rogue.php").write_bytes(b"untracked")
            with self.assertRaises(SystemExit):m.reviewed_source(args,q,src,m.collect(src))


if __name__=="__main__":unittest.main()
