"""Synthetic negative contract checks for the exact D01 one-case Owner preflight/publish guard."""
import copy
import datetime
import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("d01_onecase", Path(__file__).resolve().parents[1] / "scripts/d01-v084-exact-main-artifact-onecase.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

HEAD = 'a' * 40
ENV = {"GITHUB_REPOSITORY": MODULE.RUNNER,
       "GITHUB_ACTOR": "llhzx2018",
       "GITHUB_TRIGGERING_ACTOR": "llhzx2018",
       "GITHUB_RUN_ATTEMPT": "1"}

def fixture(action='opened'):
    title = MODULE.BASE_TITLE if action != 'edited' else MODULE.GO_TITLE
    return {
        "action": action, "repository": {"full_name": MODULE.RUNNER},
        "sender": {"login": "llhzx2018"},
        "pull_request": {
            "base": {"ref": "main"},
            "head": {"ref": "release/d01-v084-exact-main-artifact-once",
                     "sha": HEAD, "repo": {"full_name": MODULE.RUNNER}},
            "user": {"login": "llhzx2018"}, "title": title,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
        },
        "changes": {"title": {"from": MODULE.BASE_TITLE}} if action == 'edited' else {}
    }

class TestOneCasePreRelease(unittest.TestCase):
    def admit(self, event, mode='proof', overrides=None):
        with patch.dict(os.environ, {**ENV, **(overrides or {})}, clear=False):
            return MODULE.exact_pr_event(event, mode)

    def test_positive_proof_before_go(self):
        self.assertEqual(self.admit(fixture())['title'], MODULE.BASE_TITLE)
        self.assertEqual(self.admit(fixture('synchronize'))['title'], MODULE.BASE_TITLE)

    def test_positive_formal_go_only_on_exact_owner_edit(self):
        self.assertEqual(self.admit(fixture('edited'), 'publish')['title'], MODULE.GO_TITLE)

    def test_no_publication_from_initial_pr_event(self):
        with self.assertRaisesRegex(RuntimeError, 'FRESH_EXPLICIT_FORMAL_GO'):
            self.admit(fixture(), 'publish')

    def test_block_all_identity_and_go_replay_variants(self):
        mutators = [
            lambda e: e['sender'].update(login='attacker'),
            lambda e: e['repository'].update(full_name='llhzx2018/other'),
            lambda e: e['pull_request']['base'].update(ref='other'),
            lambda e: e['pull_request']['head'].update(ref='release/d01-another'),
            lambda e: e['pull_request']['head']['repo'].update(full_name='attacker/repo'),
            lambda e: e['pull_request']['user'].update(login='attacker'),
            lambda e: e['pull_request'].update(title='fake Owner GO'),
            lambda e: e['changes']['title'].update({"from":'fake origin'}),
        ]
        for mutate in mutators:
            event = fixture('edited')
            mutate(event)
            with self.subTest(event=event):
                with self.assertRaises(RuntimeError):
                    self.admit(event, 'publish')
        for env in [{"GITHUB_REPOSITORY": "attacker/runner"},
                    {"GITHUB_ACTOR": "attacker"},
                    {"GITHUB_TRIGGERING_ACTOR": "attacker"},
                    {"GITHUB_RUN_ATTEMPT": "2"}]:
            with self.subTest(env=env):
                with self.assertRaises(RuntimeError):
                    self.admit(fixture('edited'), 'publish', env)

    def test_old_go_expired(self):
        event = fixture('edited')
        old = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=2)
        event['pull_request']['updated_at'] = old.isoformat()
        with self.assertRaisesRegex(RuntimeError, 'OWNER_GO_FRESHNESS'):
            self.admit(event, 'publish')

    def test_wide_release_gate_not_accepted(self):
        self.assertEqual(MODULE.SOURCE, MODULE.MERGE)
        self.assertNotEqual(MODULE.SOURCE, MODULE.REVIEWED)
        self.assertEqual(len(MODULE.CONTROL_FILES), 3)
        self.assertEqual(MODULE.SITE_BYTES, 809986)
        self.assertEqual(MODULE.REGISTRY_BYTES, 477911)
        self.assertEqual(MODULE.ART_ID, 16022762447)
        self.assertEqual(len(MODULE.FILES), 8)
        self.assertNotIn('gh release create', MODULE.BASE_TITLE)

class TestExactPrivateHoldTransfer(unittest.TestCase):
    def synthetic(self, path):
        import hashlib
        original = {}
        for index, name in enumerate(MODULE.FILES):
            payload = ("NONPRIVATE_SYNTHETIC_" + str(index)).encode()
            file = path / name
            file.write_bytes(payload)
            original[name] = (len(payload), hashlib.sha256(payload).hexdigest())
        return original

    def test_private_hold_exact_eight_and_tampering_refused(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory(prefix='d01-synthetic-') as tmp:
            root = Path(tmp)
            source = root / 'release-inputs' / 'v0.8.4'
            source.mkdir(parents=True)
            fake = self.synthetic(source)
            with patch.object(MODULE, 'HOLD_BYTES_SHA', fake):
                self.assertTrue(MODULE.verify_hold_file_set(source))
                extra = source / 'extra-private-file'
                extra.write_text('should be rejected')
                with self.assertRaisesRegex(RuntimeError, 'EXACT_EIGHT_TRANSFER_FILES'):
                    MODULE.verify_hold_file_set(source)
                extra.unlink()
                victim = source / MODULE.SITE
                original = victim.read_bytes()
                victim.write_bytes(original + b'TAMPER')
                with self.assertRaisesRegex(RuntimeError, 'ORIGINAL_HOLD_BYTES'):
                    MODULE.verify_hold_file_set(source)
                victim.write_bytes(original)
                victim.unlink()
                victim.symlink_to(source / MODULE.REGISTRY)
                with self.assertRaisesRegex(RuntimeError, 'ORIGINAL_HOLD_BYTES'):
                    MODULE.verify_hold_file_set(source)

    def test_private_hold_single_commit_parent_scope_and_cleanup_contract(self):
        import tempfile
        from pathlib import Path
        head = 'e' * 40
        expected_paths = sorted(MODULE.HOLD_ROOT + '/' + name for name in MODULE.FILES)
        with tempfile.TemporaryDirectory(prefix='d01-synthetic-') as tmp:
            root = Path(tmp)
            checkout = root / 'checkout'
            source = checkout / MODULE.HOLD_ROOT
            source.mkdir(parents=True)
            fake = self.synthetic(source)
            out = root / 'out'
            def git(*cmd, **_):
                command = cmd[3]
                if command == 'rev-parse':
                    return head
                if command == 'rev-list':
                    return head + ' ' + MODULE.HOLD_BASE
                if command == 'diff':
                    return '\n'.join(expected_paths)
                if command == 'status':
                    return ''
                raise AssertionError('unexpected git command: ' + repr(cmd))
            with patch.object(MODULE, 'HOLD_BYTES_SHA', fake), \
                 patch.object(MODULE, 'execute', side_effect=git), \
                 patch.object(MODULE, 'validate_staged_packages', side_effect=lambda d: d):
                # A synthetic fixture must never emit the genuine private-byte PASS receipt.
                import contextlib, io
                synthetic_stdout = io.StringIO()
                with contextlib.redirect_stdout(synthetic_stdout):
                    self.assertEqual(MODULE.verify_private_hold_checkout(checkout, out), out)
                self.assertIn('commit=' + head, synthetic_stdout.getvalue())
                self.assertEqual(sorted(p.name for p in out.iterdir()), sorted(MODULE.FILES))
                def fake_bad_parent(*cmd, **kw):
                    result = git(*cmd, **kw)
                    if cmd[3] == 'rev-list':
                        return head + ' ' + 'f'*40
                    return result
                with patch.object(MODULE, 'execute', side_effect=fake_bad_parent):
                    with self.assertRaisesRegex(RuntimeError, 'HOLD_SINGLE_COMMIT'):
                        MODULE.verify_private_hold_checkout(checkout, root/'invalid')
                def fake_extra_path(*cmd, **kw):
                    result = git(*cmd, **kw)
                    if cmd[3] == 'diff':
                        return result + '\nsrc/product.vue'
                    return result
                with patch.object(MODULE, 'execute', side_effect=fake_extra_path):
                    with self.assertRaisesRegex(RuntimeError, 'HOLD_ONLY_ORIGINAL_EIGHT_FILES'):
                        MODULE.verify_private_hold_checkout(checkout, root/'invalid')


class TestZipPathSecurity(unittest.TestCase):
    def test_exact_zip_path_negative_variants(self):
        import io, zipfile, stat, warnings
        def check(names, symlink=False):
            buf = io.BytesIO()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                with zipfile.ZipFile(buf, 'w') as z:
                    for n in names:
                        info = zipfile.ZipInfo(n)
                        if symlink:
                            info.create_system = 3
                            info.external_attr = (stat.S_IFLNK | 0o777) << 16
                        z.writestr(info, b'synthetic')
            buf.seek(0)
            with zipfile.ZipFile(buf) as z:
                return MODULE.safe_zip_paths(z)
        self.assertEqual(check(['assets/main.js']), ['assets/main.js'])
        for n in ['../escape', '/abs', 'a\\b', 'a//b', 'a/./b', 'a/.hidden', 'C:/evil', 'a/']:
            with self.subTest(path=n), self.assertRaisesRegex(RuntimeError, 'ZIP_PATH_OR_TYPE'):
                check([n])
        with self.assertRaisesRegex(RuntimeError, 'ZIP_PATH_OR_TYPE'):
            check(['asset.js'], True)
        with self.assertRaisesRegex(RuntimeError, 'ZIP_DUPLICATE_OR_CRC'):
            check(['asset.js', 'asset.js'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
