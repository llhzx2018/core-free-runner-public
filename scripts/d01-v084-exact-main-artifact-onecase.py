#!/usr/bin/env python3
"""D01 v0.8.4 exact merged-main one-case; publication only after explicit fresh Owner GO."""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

SOURCE = '06bc93750e8e593f5545c822bd2b98a150bd7a65'
MERGE = SOURCE
REVIEWED = 'ae00b76d5fb3855ed13558c0ad539ab9b4a78661'
TREE = 'ff7f107739430c557ece48fb27d76126ee6c4013'
ART_ID = 16022762447
ART_OUTER_SHA = 'a750b5dad61e0e6afb853ef872d1a483747ca5ea1f453e0fcb40ac68b9955066'
ART_OUTER_BYTES = 1297299
SITE = 'vf-ui-site-v0.8.4.zip'
REGISTRY = 'vf-ui-registry-v0.8.4.zip'
SITE_SHA = '68ec78a20bbadfbbdf965e0ea4f841f99f00c90eea94c1ba9877a7bedec4254c'
REGISTRY_SHA = '5676316bc34a0b11c64f9fb273ed56e6997aa0e78c2e98df5d5af470442a909c'
SITE_BYTES = 809986
REGISTRY_BYTES = 477911
RUN_ID = 47732931337
GOV_MERGE = '74773c5b8f79eafdd0762c0074fd9893bd268b76'
HOLD_COMMIT = '07231f48f9989bf02c507e8e0fda3b9896ae76a5'
GOV_PR = 263
GOV_HEAD = 'cbb9e72d29373b1ed1f7000a82b9fca43eb57316'
GOV_BASE = 'dac8410353cb733ce5e981b2971e8fc900b1c7da'
D01_PR = 67
D01_HEAD = REVIEWED
REPO = 'llhzx2018/dev-ui'
RUNNER = 'llhzx2018/system-runner-public'
BASE_TITLE = 'verification(D01): v0.8.4 exact main / original private bytes, NO PUBLISH'
GO_TITLE = 'release(D01): v0.8.4 06bc9375 ORIGINAL-16022762447 OWNER-FORMAL-GO'
FILES = (SITE, REGISTRY, 'SHA256SUMS', 'RELEASE_PROVENANCE.json',
         'STATIC_BROWSER_PROOF.json', 'VF-UI-v0.8.4-Usage-ZH.md',
         'VF-UI-v0.8.4-Registry-AI.md', 'VF-UI-v0.8.4-Pages-Owner.md')

# Only the eight bytes-exact files transferred by an already authorized Owner reader.
# This private-Git path is not a retry of the Public Publisher's denied Actions API.
HOLD_BRANCH = 'd01-v084-final-main-artifact-hold'
HOLD_ROOT = 'release-inputs/v0.8.4'
HOLD_BASE = SOURCE
HOLD_BYTES_SHA = {
    'vf-ui-site-v0.8.4.zip': (809986, '68ec78a20bbadfbbdf965e0ea4f841f99f00c90eea94c1ba9877a7bedec4254c'),
    'vf-ui-registry-v0.8.4.zip': (477911, '5676316bc34a0b11c64f9fb273ed56e6997aa0e78c2e98df5d5af470442a909c'),
    'SHA256SUMS': (180, '79644565c2dfd2afc7ed09481329a5e9f41aae880f503ce8b55d833fb9ff8931'),
    'RELEASE_PROVENANCE.json': (861, 'a55d8483a0f45ac31209588aac78d592ebaedf3875f0bb4294c9325a9e051123'),
    'STATIC_BROWSER_PROOF.json': (1493, 'c101461735e731435d918831f31697e71538e4d30ff2f748a802a91b746a7b84'),
    'VF-UI-v0.8.4-Usage-ZH.md': (2279, '430e3293c3c3dfa904be0d99f7c9f2f6474ba7e35e4bc4989fddf44cd9683c02'),
    'VF-UI-v0.8.4-Registry-AI.md': (3709, '5dbe959f3c2572223c352c460cac07fc91129359b4e27ff47248a20709f57280'),
    'VF-UI-v0.8.4-Pages-Owner.md': (886, 'd33fb8a2aba2e3824c4d40ef253c38a830dd3ffca9ff09c698a5849120ee2f4c'),
}

WORKFLOW = '.github/workflows/d01-v084-exact-main-artifact-onecase.yml'
SCRIPT = 'scripts/d01-v084-exact-main-artifact-onecase.py'
TEST = 'tests/d01-v084-exact-main-artifact.test.py'
CONTROL_FILES = {WORKFLOW, SCRIPT, TEST}

def require(test, code):
    if not test:
        raise RuntimeError('D01_V084_DENIED:' + code)

def execute(*args, token=None, cwd=None):
    env = dict(os.environ)
    if token is not None:
        env['GH_TOKEN'] = token
    return subprocess.check_output(args, text=True, cwd=cwd, env=env).strip()

def api(repo, path='', token=None):
    return json.loads(execute('gh', 'api', 'repos/' + repo + path, token=token))

def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()

def hash_file(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def exact_pr_event(event, kind):
    require(event.get('action') in ('opened', 'synchronize', 'edited'), 'EVENT_ACTION')
    pr = event.get('pull_request') or {}
    require(event.get('repository', {}).get('full_name') == RUNNER and
            pr.get('base', {}).get('ref') == 'main' and
            pr.get('head', {}).get('repo', {}).get('full_name') == RUNNER and
            pr.get('head', {}).get('ref') == 'release/d01-v084-exact-main-artifact-once' and
            pr.get('user', {}).get('login') == 'llhzx2018' and
            event.get('sender', {}).get('login') == 'llhzx2018', 'OWNER_PR')
    require(os.getenv('GITHUB_REPOSITORY') == RUNNER and
            os.getenv('GITHUB_ACTOR') == 'llhzx2018' and
            os.getenv('GITHUB_TRIGGERING_ACTOR') == 'llhzx2018' and
            os.getenv('GITHUB_RUN_ATTEMPT') == '1', 'OWNER_RUN')
    if kind == 'publish':
        require(event['action'] == 'edited' and
                pr.get('title') == GO_TITLE and
                event.get('changes', {}).get('title', {}).get('from') == BASE_TITLE,
                'FRESH_EXPLICIT_FORMAL_GO')
        delta = (datetime.datetime.now(datetime.timezone.utc) -
                 datetime.datetime.fromisoformat(pr['updated_at'].replace('Z', '+00:00'))).total_seconds()
        require(0 <= delta <= 3600, 'OWNER_GO_FRESHNESS')
    else:
        require((event['action'] in ('opened', 'synchronize') and pr.get('title') == BASE_TITLE) or
                (event['action'] == 'edited' and pr.get('title') == GO_TITLE and
                 event.get('changes', {}).get('title', {}).get('from') == BASE_TITLE),
                'PROOF_ONLY_PR')
    return pr

def exact_control(event):
    actual = execute('git', 'rev-parse', 'HEAD')
    require(actual == event['pull_request']['head']['sha'], 'RUNNER_CHECKOUT_HEAD')
    base = execute('git', 'merge-base', 'HEAD', 'origin/main')
    diff = set(execute('git', 'diff', '--name-only', base, 'HEAD').splitlines())
    require(diff == CONTROL_FILES, 'ONECASE_TWO_CONTROL_FILES_ONLY')
    require(not execute('git', 'status', '--porcelain', '--untracked-files=no'), 'CLEAN_RUNNER_CONTROL')

def source_proofs(read_token):
    """Verify merged one-case authority and exact restored canonical source."""
    repo = api(REPO, token=read_token)
    require(repo['id'] == 1480367609 and repo['private'] is True and
            repo['full_name'] == REPO, 'EXACT_PRIVATE_REPO')
    gov = Path('private-gov')
    d01 = Path('private-d01')
    def git(directory, rev):
        return execute('git', '-C', str(directory), 'rev-parse', rev)
    require(git(gov, 'HEAD') == GOV_MERGE and
            git(gov, 'HEAD^{tree}') == '2af4746d2fb51aff641b1d39c06627f8bcb88641' and
            git(gov, 'HEAD^1') == GOV_BASE and git(gov, 'HEAD^2') == GOV_HEAD, 'GOV263_EXACT_MERGED_CASE')
    require(execute('git', '-C', str(gov), 'hash-object',
            'governance/release/cases/D01_V084_EXACT_MAIN_RETAINED_PACKAGE_20261207.md')
            == 'f5c7d18c5e6b55a33b1c601a66a90e977d98fc0d' and
            execute('git', '-C', str(gov), 'hash-object', 'CURRENT.md')
            == '3de191d7cca0ef3be45e3e6fe6c66b4ec401da67', 'GOV_CASE_AND_CURRENT_BLOBS')
    require(git(d01, 'HEAD') == SOURCE and git(d01, 'HEAD^2') == REVIEWED and
            git(d01, 'HEAD^{tree}') == git(d01, REVIEWED + '^{tree}') == TREE and
            (d01 / 'VERSION').read_text().strip() == '0.8.4', 'D01_EXACT_MAIN_SOURCE_TREE')
    require(api(REPO, '/git/ref/heads/main', read_token)['object']['sha'] == SOURCE,
            'CURRENT_D01_MAIN_PIN')
    require(api('llhzx2018/gov-doc', '/git/ref/heads/main', read_token)['object']['sha'] == GOV_MERGE, 'GOV263_LIVE_EFFECTIVE_MAIN')
    require(api(REPO, '/git/ref/heads/' + HOLD_BRANCH, read_token)['object']['sha'] == HOLD_COMMIT, 'EXACT_PRIVATE_HOLD_PIN')
    print('D01_V084_EFFECTIVE_GOV_AND_RESTORED_FINAL_MAIN_IDENTITY=PASS')
    return SOURCE


def safe_zip_entry(z, name, limit=80 * 1024 * 1024):
    require(z.namelist().count(name) == 1, 'ZIP_ENTRY:' + name)
    item = z.getinfo(name)
    require(not name.startswith('/') and '..' not in Path(name).parts and
            item.file_size > 0 and item.file_size <= limit and
            stat.S_IFMT(item.external_attr >> 16) != stat.S_IFLNK, 'ZIP_ENTRY_SAFETY:' + name)
    return z.read(item)

def safe_zip_paths(z):
    names = z.namelist()
    require(len(names) == len(set(names)), 'ZIP_DUPLICATE_OR_CRC')
    for info in z.infolist():
        n = info.filename
        require(bool(n) and info.orig_filename == n and not n.startswith('/') and
                '\\' not in n and '\x00' not in n and ':' not in n and
                all(p not in ('', '.', '..') and not p.startswith('.') for p in n.split('/')) and
                stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG) and
                info.file_size < 25*1024*1024, 'ZIP_PATH_OR_TYPE')
    require(z.testzip() is None, 'ZIP_DUPLICATE_OR_CRC')
    return names


def validate_staged_packages(out):
    require(verify_hold_file_set(out), 'EIGHT_ONLY_STAGED_PACKAGES')
    require((out / SITE).stat().st_size == SITE_BYTES and
            hash_file(out / SITE) == SITE_SHA and
            (out / REGISTRY).stat().st_size == REGISTRY_BYTES and
            hash_file(out / REGISTRY) == REGISTRY_SHA, 'ORIGINAL_DUAL_ZIP_EXACT_BYTES')
    require((out / 'SHA256SUMS').read_text().splitlines() ==
            [SITE_SHA + '  ' + SITE, REGISTRY_SHA + '  ' + REGISTRY], 'EXACT_SHA256SUMS')
    def identity(obj):
        return obj['version'] == '0.8.4' and obj['tag'] == 'v0.8.4' and (
            obj['source_commit'], obj['source_tree'], obj['distribution_status']) == (
            SOURCE, TREE, 'formal-eligible')
    p = json.loads((out / 'RELEASE_PROVENANCE.json').read_text())
    require(identity(p) and p['release_profile'] == 'PRIVATE_STATIC_ARTIFACT' and
            p['site_package']['registry_source_included'] is False and
            p['registry_package']['distribution_visibility'] == 'PRIVATE_GITHUB_RELEASE',
            'PRIVATE_ORIGINAL_PROVENANCE')
    with zipfile.ZipFile(out / SITE) as z:
        names = safe_zip_paths(z)
        require(len(names) == 148 and len(set(names)) == 148 and
                set(['index.html', 'robots.txt', 'release.json']) <= set(names) and
                all(not n.endswith(('.vue', '.ts', '.tsx', '.map')) and
                    not n.startswith(('registry/', 'scripts/', 'src/', 'tests/')) and
                    '..' not in Path(n).parts and not n.startswith('/') for n in names),
                'PUBLIC_COMPILED_ONLY')
        require(identity(json.loads(safe_zip_entry(z, 'release.json'))), 'PUBLIC_SITE_SOURCE')
        html = safe_zip_entry(z, 'index.html').lower()
        require(b'noindex' in html and b'index' in html and
                b'disallow' in safe_zip_entry(z, 'robots.txt').lower(),
                'PRIVATE_NOINDEX_AND_ROBOTS')
    with zipfile.ZipFile(out / REGISTRY) as z:
        require(len(safe_zip_paths(z)) == 158, 'REGISTRY_ARCHIVE_PATHS')
        require(identity(json.loads(safe_zip_entry(z, 'PROVENANCE.json'))), 'REGISTRY_PROVENANCE')
        manifest = json.loads(safe_zip_entry(z, 'registry/registry.json'))
        require(manifest['version'] == '0.8.4' and manifest['status'] == 'stable' and
                len(manifest['assets']) == 106 and
                manifest['identity']['source_commit'] == SOURCE and
                manifest['identity']['source_tree'] == TREE, 'REGISTRY_106_SOURCE')
        require(len({a['name'] for a in manifest['assets']}) == 106, 'REGISTRY_UNIQUE_IDS')
        checked = set()
        for a in manifest['assets']:
            for f in a['files']:
                path = 'registry/' + f['path']
                payload = safe_zip_entry(z, path)
                require(len(payload) == f['bytes'] and hash_bytes(payload) == f['sha256'],
                        'REGISTRY_FILE_IDENTITY')
                checked.add(path)
        require(len(checked) == 152, 'REGISTRY_DECLARED_FILE_COUNT')
    browser = json.loads((out / 'STATIC_BROWSER_PROOF.json').read_text())
    expected = {('chromium', 390), ('chromium', 768), ('chromium', 1440),
                ('firefox', 1440), ('webkit', 1440)}
    require(browser['schema'] == 'vf.ui.static-package-browser-proof/2' and
            browser['version'] == '0.8.4' and browser['origin'] == 'http://ui.lanlihong.com:4174' and len(browser['proof']) == 5 and
            {(x['engine'], x['width']) for x in browser['proof']} == expected and
            all(x['home_status'] == 200 and x['refresh_status'] in (200, 304)
                and x['page_errors'] == x['external_requests'] == 0 and
                x['overflow'] is False and x['prototypes'] == 7 for x in browser['proof']),
            'FIVE_ACTUAL_EXTRACTED_BROWSER_PROOFS')
    print('D01_ORIGINAL_RELEASE_PACKAGE_PROOF=PASS')
    return out

def verify_hold_file_set(source_dir):
    """Byte-identity gate usable with private checkout and synthetic negative tests."""
    require(source_dir.is_dir() and not source_dir.is_symlink(), 'PRIVATE_HOLD_DIRECTORY')
    require(set(p.name for p in source_dir.iterdir()) == set(FILES) ==
            set(HOLD_BYTES_SHA), 'EXACT_EIGHT_TRANSFER_FILES')
    for name, (size, sha) in HOLD_BYTES_SHA.items():
        item = source_dir / name
        require(stat.S_ISREG(item.lstat().st_mode) and
                item.stat().st_size == size and
                hash_file(item) == sha, 'ORIGINAL_HOLD_BYTES:' + name)
    return True

def verify_private_hold_checkout(checkout, out):
    """A03-style one-commit hold: private D01 Git only, never Public Git/Artifact."""
    require(checkout.is_dir() and not checkout.is_symlink(), 'D01_PRIVATE_HOLD_CHECKOUT')
    def git(*a):
        return execute('git', '-C', str(checkout), *a)
    head = git('rev-parse', 'HEAD')
    parents = git('rev-list', '--parents', '-n', '1', 'HEAD').split()
    require(parents == [head, HOLD_BASE], 'HOLD_SINGLE_COMMIT_ON_EXACT_D01_MAIN')
    changed = set(git('diff', '--name-only', HOLD_BASE, 'HEAD').splitlines())
    expected = {HOLD_ROOT + '/' + n for n in FILES}
    require(changed == expected and len(changed) == 8, 'HOLD_ONLY_ORIGINAL_EIGHT_FILES')
    require(not git('status', '--porcelain', '--untracked-files=all'), 'HOLD_CHECKOUT_CLEAN')
    transferred = checkout / HOLD_ROOT
    verify_hold_file_set(transferred)
    require(not out.exists(), 'PRIVATE_STAGE_ALREADY_EXISTS')
    out.mkdir(mode=0o700, parents=True)
    for name in FILES:
        data = transferred / name
        target = out / name
        shutil.copyfile(data, target)
        target.chmod(0o600)
    print('D01_V084_PRIVATE_D01_GIT_EIGHT_BYTE_EXACT_HOLD=PASS commit=' + head)
    return validate_staged_packages(out)


def publisher_write_probe(write_token):
    r = api(REPO, token=write_token)
    require(r['id'] == 1480367609 and r['private'] is True and
            r.get('permissions', {}).get('push') is True, 'D01_PUBLISHER_WRITE_SCOPE')
    print('D01_PREEXISTING_WRITE_TOKEN_REPOSITORY_SCOPE=PASS_NON_MUTATING')

def absences(write_token):
    def get(path):
        cmd = subprocess.run(['gh', 'api', 'repos/' + REPO + path],
                             text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             env={**os.environ, 'GH_TOKEN': write_token})
        require(cmd.returncode in (0, 1), 'RELEASE_API_ERROR')
        if cmd.returncode == 0:
            return True
        # Independently read HTTP status to distinguish 404 from forbidden.
        try:
            request = urllib.request.Request('https://api.github.com/repos/' + REPO + path,
                headers={'Authorization':'Bearer '+write_token, 'Accept':'application/vnd.github+json'})
            urllib.request.urlopen(request, timeout=20)
        except urllib.error.HTTPError as e:
            require(e.code == 404, 'TAG_OR_RELEASE_NOT_READABLE')
            return False
        raise RuntimeError('D01_V084_DENIED:AMBIGUOUS_RELEASE_API')
    require(not get('/git/ref/tags/v0.8.4') and
            not get('/releases/tags/v0.8.4'), 'DUPLICATE_FORMAL_RELEASE')

def release_exact(write_token, directory):
    absences(write_token)
    paths = [str(directory / x) for x in FILES]
    env = dict(os.environ)
    env['GH_TOKEN'] = write_token
    subprocess.run(['gh', 'release', 'create', 'v0.8.4', *paths,
                    '--repo', REPO, '--target', SOURCE, '--title', 'VF UI v0.8.4',
                    '--notes', ('Private verified original stable Site/Registry package. '
                                'Exact merged PR #67 main source 06bc9375, '
                                'tree ff7f1077. Registry stays private; '
                                'Pages production requires separate Owner deploy GO.')],
                   check=True, env=env)
    tag = api(REPO, '/git/ref/tags/v0.8.4', write_token)
    remote = api(REPO, '/releases/tags/v0.8.4', write_token)
    require(tag['object']['sha'] == SOURCE and tag['object']['type'] == 'commit' and
            remote['tag_name'] == 'v0.8.4' and remote['target_commitish'] == SOURCE and
            not remote['draft'] and not remote['prerelease'], 'OFFICIAL_TAG_RELEASE_IDENTITY')
    assets = {a['name']: a for a in remote['assets']}
    require(set(assets) == set(FILES), 'OFFICIAL_EIGHT_ASSETS')
    remote_dir = directory.parent / 'remote'
    remote_dir.mkdir(mode=0o700)
    subprocess.run(['gh', 'release', 'download', 'v0.8.4', '--repo', REPO,
                    '--dir', str(remote_dir)], check=True, env=env)
    for name in FILES:
        a = assets[name]
        content = remote_dir / name
        require(content.exists() and content.stat().st_size == (directory / name).stat().st_size
                and hash_file(content) == hash_file(directory / name) and
                a['size'] == content.stat().st_size and
                a['digest'] == 'sha256:' + hash_file(content) and
                a['state'] == 'uploaded', 'OFFICIAL_REMOTE_ASSET_BYTES:' + name)
    print('D01_V084_FORMAL_PRIVATE_RELEASE_REMOTE_EIGHT_ASSETS=PASS')
    print('D01_V084_RELEASE_ID=' + str(remote['id']))
    print('D01_V084_SITE_ASSET_ID=' + str(assets[SITE]['id']))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', required=True, choices=('probe', 'proof', 'publish', 'selftest'))
    parser.add_argument('--tmp', required=True)
    args = parser.parse_args()
    if args.mode == 'selftest':
        require(SOURCE == MERGE and SOURCE != REVIEWED and len(SOURCE) == len(REVIEWED) == 40 and
                len(TREE) == 40 and len(FILES) == 8 and
                SITE_SHA != REGISTRY_SHA and SITE_BYTES < 1024 * 1024, 'SELFTEST')
        print('D01_V084_STATIC_IDENTITY_POSITIVE=PASS')
        return
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    exact_pr_event(event, 'publish' if args.mode == 'publish' else 'proof')
    exact_control(event)
    read_token = os.environ['VF_PRIVATE_READ_TOKEN']
    require(bool(read_token), 'EXISTING_PRIVATE_READ_TOKEN')
    source_proofs(read_token)
    write_token = os.environ['VF_RELEASE_WRITE_TOKEN']
    require(bool(write_token), 'EXISTING_RELEASE_WRITE_TOKEN')
    publisher_write_probe(write_token)
    absences(write_token)
    print('D01_V084_TAG_RELEASE_ABSENCE=PASS')
    if args.mode == 'probe':
        print('D01_V084_PREISSUE_READ_ONLY_PERMISSION_AND_IDENTITY=PASS')
        print('D01_V084_FORMAL_RELEASE_DISABLED=YES')
        return
    root = Path(args.tmp)
    require(not root.exists(), 'FRESH_PRIVATE_TMP')
    root.mkdir(parents=True, mode=0o700)
    packages = verify_private_hold_checkout(Path('private-hold'), root / 'packages')
    if args.mode == 'publish':
        require(execute('git', '-C', 'private-hold', 'rev-parse', 'HEAD') == HOLD_COMMIT, 'EXACT_PUBLISH_HOLD')
        source_proofs(read_token)
        release_exact(write_token, packages)
    else:
        print('D01_V084_PUBLIC_RUNNER_PRIVATE_TRANSIENT_PROOF=PASS_NO_RELEASE')

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
