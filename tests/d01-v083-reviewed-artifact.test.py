"""Synthetic negative contract checks for the exact D01 one-case Owner preflight/publish guard."""
import copy
import datetime
import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("d01_onecase", Path(__file__).resolve().parents[1] / "scripts/d01-v083-reviewed-artifact-onecase.py")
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
            "head": {"ref": "release/d01-v083-reviewed-artifact-once",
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
        self.assertNotEqual(MODULE.SOURCE, MODULE.MERGE)
        self.assertEqual(len(MODULE.CONTROL_FILES), 3)
        self.assertEqual(MODULE.SITE_BYTES, 802333)
        self.assertEqual(MODULE.REGISTRY_BYTES, 467429)
        self.assertEqual(MODULE.ART_ID, 15981651708)
        self.assertEqual(len(MODULE.FILES), 8)
        self.assertNotIn('gh release create', MODULE.BASE_TITLE)

if __name__ == '__main__':
    unittest.main(verbosity=2)
