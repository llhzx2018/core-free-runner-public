#!/usr/bin/env python3
"""D01 v0.8.3 ONE CASE: original reviewed Site/Registry bytes; no product rebuild."""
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

SOURCE = '4c1646487428b42ade62017cbd5c6cc59b462b00'
MERGE = '53f6ee52554c6467d0cf5241282e85e07f669660'
TREE = '0c08c597d6e3906af6153cb7907f44670adc191c'
ART_ID = 15981651708
ART_OUTER_SHA = '0c17f10173c10168c6fb83ecf54c85c8932a77028cf6825af9976ea349e09a7a'
ART_OUTER_BYTES = 126480795
SITE = 'vf-ui-site-v0.8.3.zip'
REGISTRY = 'vf-ui-registry-v0.8.3.zip'
SITE_SHA = '342caa804a4f198ecf400f7ac51f29cd46639358f9a88864a43ea78bef159c38'
REGISTRY_SHA = '4925110e7fc9de951cfcf035bfe0eeb6cae65633be9498c78800d46993d1d0d0'
SITE_BYTES = 802333
REGISTRY_BYTES = 467429
RUN_ID = 47634466833
GOV_PR = 261
GOV_HEAD = '0c11ed6047b5167d6f6040569d39ed3e46e9c10e'
D01_PR = 66
D01_HEAD = 'dfa923701886e1cb7a7d69916e55f98ee0867963'
REPO = 'llhzx2018/dev-ui'
RUNNER = 'llhzx2018/system-runner-public'
BASE_TITLE = 'verification(D01): v0.8.3 original reviewed source / private bytes, NO PUBLISH'
GO_TITLE = 'release(D01): v0.8.3 4c164648 ORIGINAL-15981651708 OWNER-FORMAL-GO'
FILES = (SITE, REGISTRY, 'SHA256SUMS', 'RELEASE_PROVENANCE.json',
         'STATIC_BROWSER_PROOF.json', 'VF-UI-v0.8.3-Usage-ZH.md',
         'VF-UI-v0.8.3-Registry-AI.md', 'VF-UI-v0.8.3-Pages-Owner.md')
WORKFLOW = '.github/workflows/d01-v083-reviewed-artifact-onecase.yml'
SCRIPT = 'scripts/d01-v083-reviewed-artifact-onecase.py'
TEST = 'tests/d01-v083-reviewed-artifact.test.py'
CONTROL_FILES = {WORKFLOW, SCRIPT, TEST}

def require(test, code):
    if not test:
        raise RuntimeError('D01_V083_DENIED:' + code)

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
            pr.get('head', {}).get('ref') == 'release/d01-v083-reviewed-artifact-once' and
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

def source_proofs(read_token, must_be_merged):
    repo = api(REPO, token=read_token)
    require(repo['id'] == 1480367609 and repo['private'] is True and
            repo['full_name'] == REPO, 'EXACT_PRIVATE_REPO')
    pr64 = api(REPO, '/pulls/64', read_token)
    original = api(REPO, '/git/commits/' + SOURCE, read_token)
    merged = api(REPO, '/git/commits/' + MERGE, read_token)
    require(pr64['merged'] is True and pr64['merge_commit_sha'] == MERGE and
            pr64['head']['sha'] == SOURCE and pr64['base']['ref'] == 'main' and
            len(merged['parents']) == 2 and merged['parents'][1]['sha'] == SOURCE and
            original['tree']['sha'] == merged['tree']['sha'] == TREE, 'REAL_SECOND_PARENT_AND_TREE')
    head = api(REPO, '/git/ref/heads/main', read_token)['object']['sha']
    ancestry = api(REPO, '/compare/' + MERGE + '...' + head, read_token)
    require(ancestry['status'] in ('identical', 'ahead') and
            ancestry['behind_by'] == 0, 'MERGED_PRODUCT_REMINS_IN_MAIN')
    run = api(REPO, '/actions/runs/' + str(RUN_ID), read_token)
    jobs = api(REPO, '/actions/runs/' + str(RUN_ID) + '/jobs', read_token)['jobs']
    require(run['head_sha'] == SOURCE and run['event'] == 'pull_request' and
            run['conclusion'] == 'success' and run['run_attempt'] == 1 and
            run['status'] == 'completed' and run['path'] == '.github/workflows/ci.yml' and
            len(jobs) == 1 and jobs[0]['conclusion'] == 'success' and
            len(jobs[0].get('steps', [])) >= 20, 'AUTHENTIC_NATIVE_REVIEWED_PROOF')
    artifacts = api(REPO, '/actions/runs/' + str(RUN_ID) + '/artifacts', read_token)['artifacts']
    matches = [a for a in artifacts if a['id'] == ART_ID]
    require(len(matches) == 1 and matches[0]['name'] == 'vf-ui-development-evidence' and
            matches[0]['expired'] is False and
            matches[0]['size_in_bytes'] == ART_OUTER_BYTES and
            matches[0]['digest'] == 'sha256:' + ART_OUTER_SHA, 'AUTHENTIC_RETAINED_ARTIFACT')
    gov = api('llhzx2018/gov-doc', '/pulls/' + str(GOV_PR), read_token)
    d01 = api(REPO, '/pulls/' + str(D01_PR), read_token)
    require(gov['head']['sha'] == GOV_HEAD and d01['head']['sha'] == D01_HEAD and
            gov['base']['ref'] == 'main' and d01['base']['ref'] == 'main', 'EXACT_PAIRED_PROJECT_CONTROLS')
    if must_be_merged:
        require(gov['merged'] is True and d01['merged'] is True and
                api('llhzx2018/gov-doc', '/contents/governance/release/cases/'
                    'D01_V083_ORIGINAL_TESTED_SECOND_PARENT_STATIC_RELEASE_20261206.md', read_token)['sha']
                    == '8841af78a58a78085458915277414de515aa8d32' and
                api(REPO, '/contents/scripts/checkPagesRequest.mjs', read_token)['sha']
                    == '1a5d5c79fe904187b72a6be6b8fd1e9dffcf2b03', 'PAIRED_AUTHORITIES_EFFECTIVE')
        p65 = api(REPO, '/pulls/65', read_token)
        require(p65['state'] == 'closed' and p65['merged'] is False,
                'SUPERSEDED_PR65_MUST_BE_CLOSED_UNMERGED')
    return head

def safe_zip_entry(z, name, limit=80 * 1024 * 1024):
    require(z.namelist().count(name) == 1, 'ZIP_ENTRY:' + name)
    item = z.getinfo(name)
    require(not name.startswith('/') and '..' not in Path(name).parts and
            item.file_size > 0 and item.file_size <= limit and
            stat.S_IFMT(item.external_attr >> 16) != stat.S_IFLNK, 'ZIP_ENTRY_SAFETY:' + name)
    return z.read(item)

def verify_original(artifact, out):
    require(artifact.stat().st_size == ART_OUTER_BYTES and
            hash_file(artifact) == ART_OUTER_SHA, 'OUTER_AUTHENTIC_BYTES')
    require(not out.exists(), 'PACKAGES_OUTPUT_MUST_BE_NEW')
    out.mkdir(mode=0o700, parents=True)
    with zipfile.ZipFile(artifact) as z:
        require(len(z.namelist()) == len(set(z.namelist())), 'DUPLICATE_OUTER_PATH')
        for n in FILES:
            (out / n).write_bytes(safe_zip_entry(z, 'artifacts/packages/' + n))
        proof = json.loads(safe_zip_entry(z, 'test-results/resource-coverage.json', 20 * 1024 * 1024))
        require(proof['version'] == '0.8.3' and len(proof['coverage']) == 318 and
                len(proof['checks']) == 3 and
                all(x['resources'] == 106 and x['errors'] == 0 and
                    x['external'] == 0 and x['overflow'] is False for x in proof['checks']),
                'ORIGINAL_318_RESOURCES')
    require((out / SITE).stat().st_size == SITE_BYTES and
            hash_file(out / SITE) == SITE_SHA and
            (out / REGISTRY).stat().st_size == REGISTRY_BYTES and
            hash_file(out / REGISTRY) == REGISTRY_SHA, 'ORIGINAL_DUAL_ZIP_EXACT_BYTES')
    require((out / 'SHA256SUMS').read_text().splitlines() ==
            [SITE_SHA + '  ' + SITE, REGISTRY_SHA + '  ' + REGISTRY], 'EXACT_SHA256SUMS')
    def identity(obj):
        return obj['version'] == '0.8.3' and obj['tag'] == 'v0.8.3' and (
            obj['source_commit'], obj['source_tree'], obj['distribution_status']) == (
            SOURCE, TREE, 'formal-eligible')
    p = json.loads((out / 'RELEASE_PROVENANCE.json').read_text())
    require(identity(p) and p['release_profile'] == 'PRIVATE_STATIC_ARTIFACT' and
            p['site_package']['registry_source_included'] is False and
            p['registry_package']['distribution_visibility'] == 'PRIVATE_GITHUB_RELEASE',
            'PRIVATE_ORIGINAL_PROVENANCE')
    with zipfile.ZipFile(out / SITE) as z:
        names = z.namelist()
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
        require(identity(json.loads(safe_zip_entry(z, 'PROVENANCE.json'))), 'REGISTRY_PROVENANCE')
        manifest = json.loads(safe_zip_entry(z, 'registry/registry.json'))
        require(manifest['version'] == '0.8.3' and manifest['status'] == 'stable' and
                len(manifest['assets']) == 106 and
                manifest['identity']['source_commit'] == SOURCE and
                manifest['identity']['source_tree'] == TREE, 'REGISTRY_106_SOURCE')
    browser = json.loads((out / 'STATIC_BROWSER_PROOF.json').read_text())
    expected = {('chromium', 390), ('chromium', 768), ('chromium', 1440),
                ('firefox', 1440), ('webkit', 1440)}
    require(browser['schema'] == 'vf.ui.static-package-browser-proof/2' and
            browser['version'] == '0.8.3' and len(browser['proof']) == 5 and
            {(x['engine'], x['width']) for x in browser['proof']} == expected and
            all(x['home_status'] == 200 and x['refresh_status'] in (200, 304)
                and x['page_errors'] == x['external_requests'] == 0 and
                x['overflow'] is False and x['prototypes'] == 7 for x in browser['proof']),
            'FIVE_ACTUAL_EXTRACTED_BROWSER_PROOFS')
    print('D01_ORIGINAL_RELEASE_PACKAGE_PROOF=PASS')
    return out

def download_artifact(token, path):
    url = 'https://api.github.com/repos/' + REPO + '/actions/artifacts/' + str(ART_ID) + '/zip'
    subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location',
                    '--proto', '=https', '--proto-redir', '=https', '--max-time', '300',
                    '-H', 'Authorization: Bearer ' + token,
                    '-H', 'Accept: application/vnd.github+json',
                    '-o', str(path), url], check=True)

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
        raise RuntimeError('D01_V083_DENIED:AMBIGUOUS_RELEASE_API')
    require(not get('/git/ref/tags/v0.8.3') and
            not get('/releases/tags/v0.8.3'), 'DUPLICATE_FORMAL_RELEASE')

def release_exact(write_token, directory):
    absences(write_token)
    paths = [str(directory / x) for x in FILES]
    env = dict(os.environ)
    env['GH_TOKEN'] = write_token
    subprocess.run(['gh', 'release', 'create', 'v0.8.3', *paths,
                    '--repo', REPO, '--target', SOURCE, '--title', 'VF UI v0.8.3',
                    '--notes', ('Private verified original stable Site/Registry package. '
                                'Exact reviewed source 4c164648, merged PR #64 second parent, '
                                'shared tree 0c08c597. Registry stays private; '
                                'Pages production requires separate Owner deploy GO.')],
                   check=True, env=env)
    tag = api(REPO, '/git/ref/tags/v0.8.3', write_token)
    remote = api(REPO, '/releases/tags/v0.8.3', write_token)
    require(tag['object']['sha'] == SOURCE and tag['object']['type'] == 'commit' and
            remote['tag_name'] == 'v0.8.3' and remote['target_commitish'] == SOURCE and
            not remote['draft'] and not remote['prerelease'], 'OFFICIAL_TAG_RELEASE_IDENTITY')
    assets = {a['name']: a for a in remote['assets']}
    require(set(assets) == set(FILES), 'OFFICIAL_EIGHT_ASSETS')
    remote_dir = directory.parent / 'remote'
    remote_dir.mkdir(mode=0o700)
    subprocess.run(['gh', 'release', 'download', 'v0.8.3', '--repo', REPO,
                    '--dir', str(remote_dir)], check=True, env=env)
    for name in FILES:
        a = assets[name]
        content = remote_dir / name
        require(content.exists() and content.stat().st_size == (directory / name).stat().st_size
                and hash_file(content) == hash_file(directory / name) and
                a['size'] == content.stat().st_size and
                a['digest'] == 'sha256:' + hash_file(content) and
                a['state'] == 'uploaded', 'OFFICIAL_REMOTE_ASSET_BYTES:' + name)
    print('D01_V083_FORMAL_PRIVATE_RELEASE_REMOTE_EIGHT_ASSETS=PASS')
    print('D01_V083_RELEASE_ID=' + str(remote['id']))
    print('D01_V083_SITE_ASSET_ID=' + str(assets[SITE]['id']))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', required=True, choices=('proof', 'publish', 'selftest'))
    parser.add_argument('--tmp', required=True)
    args = parser.parse_args()
    if args.mode == 'selftest':
        require(SOURCE != MERGE and len(SOURCE) == len(MERGE) == 40 and
                len(TREE) == 40 and len(FILES) == 8 and
                SITE_SHA != REGISTRY_SHA and SITE_BYTES < 1024 * 1024, 'SELFTEST')
        print('D01_V083_STATIC_IDENTITY_POSITIVE=PASS')
        return
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    exact_pr_event(event, args.mode)
    exact_control(event)
    read_token = os.environ['VF_PRIVATE_READ_TOKEN']
    require(bool(read_token), 'EXISTING_PRIVATE_READ_TOKEN')
    source_proofs(read_token, args.mode == 'publish')
    if args.mode == 'publish':
        write_token = os.environ['VF_RELEASE_WRITE_TOKEN']
        require(bool(write_token), 'EXISTING_RELEASE_WRITE_TOKEN')
        publisher_write_probe(write_token)
    root = Path(args.tmp)
    require(not root.exists(), 'FRESH_PRIVATE_TMP')
    root.mkdir(parents=True, mode=0o700)
    archive = root / 'original.zip'
    download_artifact(read_token, archive)
    packages = verify_original(archive, root / 'packages')
    if args.mode == 'publish':
        release_exact(write_token, packages)
    else:
        print('D01_V083_PUBLIC_RUNNER_PRIVATE_TRANSIENT_PROOF=PASS_NO_RELEASE')

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
