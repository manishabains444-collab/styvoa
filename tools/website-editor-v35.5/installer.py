"""Install Styvoa's Website Editor into the existing complete Firebase project."""
from pathlib import Path
import argparse
import atexit
import concurrent.futures
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import socket
import zipfile

import hosting_guard as hosting

SITE = 'https://styvoa.web.app'
RULES_HOST = 'firebaserules.googleapis.com'
RULES_HELPERS = ('rules_patch.py', 'rules_preflight.py', 'website_editor.rules')


def stop(message):
    raise SystemExit('STOP: ' + message)


def safe_name(name):
    return (isinstance(name, str) and bool(name) and not name.startswith('/')
            and '\\' not in name and '..' not in Path(name).parts
            and Path(name).as_posix() == name)


def load_bundle(path):
    with zipfile.ZipFile(path) as bundle:
        manifest = json.loads(bundle.read('manifest.json'))
        if manifest.get('release') != 'Styvoa-Website-Editor-v35':
            stop('This is not the reviewed Website Editor package.')
        payload = {}
        for name, row in manifest['files'].items():
            if not safe_name(name) or name.startswith('__/'):
                stop('Unsafe public package path.')
            content = bundle.read('public/' + name)
            if hosting.digest(content) != row['after']:
                stop('Package checksum failed: ' + name)
            payload[name] = content
        temporary = tempfile.TemporaryDirectory(prefix='styvoa-editor-check-')
        atexit.register(temporary.cleanup)
        support = Path(temporary.name)
        for name in RULES_HELPERS:
            content = bundle.read('rules/' + name)
            if hosting.digest(content) != manifest['support']['rules/' + name]:
                stop('Rules helper checksum failed: ' + name)
            (support / name).write_bytes(content)
    sys.path.insert(0, str(support))
    helper = importlib.import_module('rules_preflight')
    return manifest, payload, helper, temporary


def make_rules_request(token):
    opener = urllib.request.build_opener(hosting.NoRedirect())

    def request(url, method='GET', data=None, authenticated=True):
        parts = urllib.parse.urlsplit(url)
        if (parts.scheme != 'https' or parts.hostname != RULES_HOST
                or parts.port not in (None, 443) or parts.username or parts.password
                or not (parts.path.startswith('/v1/projects/styvoa/') or parts.path == '/v1/projects/styvoa:test')):
            stop('Unexpected Rules API destination.')
        if method not in ('GET', 'POST') or (method == 'POST' and parts.path != '/v1/projects/styvoa:test'):
            stop('This installer only reads/tests rules through the API. Publication uses the Firebase CLI.')
        headers = {'Content-Type': 'application/json', 'Cache-Control': 'no-cache'}
        if authenticated:
            headers['Authorization'] = 'Bearer ' + token
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        for attempt in range(3):
            try:
                with opener.open(req, timeout=45) as response:
                    return json.loads(response.read())
            except urllib.error.HTTPError as error:
                # Do not print bearer credentials or large service-response bodies.
                stop('Firebase Rules read/test returned HTTP ' + str(error.code) + '. No rules were published by this API request.')
            except urllib.error.URLError as error:
                if not isinstance(error.reason, socket.gaierror):
                    raise
                if attempt == 2:
                    stop('DNS lookup failed after three read-only rules checks for ' +
                         parts.hostname + '. No files or rules changed.')
                print('Temporary DNS lookup error for Rules API. Retrying read-only check...', flush=True)
                time.sleep(attempt + 1)
    return request


def plan_rules_files(root, public, config_bytes, checked):
    config = json.loads(config_bytes)
    firestore = config.get('firestore')
    if firestore is None:
        firestore = {}
    if not isinstance(firestore, dict) or firestore.get('database', '(default)') != '(default)':
        stop('Expected one default Firestore database. Multiple database configurations need review.')
    if firestore.get('predeploy') or firestore.get('postdeploy'):
        stop('Firestore deploy hooks need review before this focused editor installation.')
    relative = firestore.get('rules', 'firestore.rules')
    if not safe_name(relative):
        stop('Unexpected local Firestore rules path.')
    target = root / relative
    if target.is_symlink() or any(p.is_symlink() for p in target.parents if p.is_relative_to(root)):
        stop('Firestore rules source contains a symlink.')
    resolved = target.resolve()
    if not resolved.is_relative_to(root) or resolved.is_relative_to(public):
        stop('Firestore rules must be inside the project and outside the public website directory.')
    before = checked['before_source']['files'][0]['content'].encode()
    after = checked['source']['files'][0]['content'].encode()
    local_before = target.read_bytes() if target.exists() else None
    if local_before is not None and local_before not in (before, after):
        stop('Local Firestore rules differ from the active reviewed rules. Newer local work was not overwritten.')
    next_config = {**config, 'firestore': {**firestore, 'rules': relative}}
    next_config_bytes = config_bytes if next_config == config else (json.dumps(next_config, indent=2) + '\n').encode()
    return {'path': target, 'relative': relative, 'local_before': local_before,
            'active_before': before, 'after': after, 'config_after': next_config_bytes}


def replace_file(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix='.' + path.name + '.sty35-', dir=path.parent)
    try:
        with os.fdopen(handle, 'wb') as out:
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def write_receipt(backup, receipt):
    replace_file(backup / 'receipt.json', (json.dumps(receipt, indent=2) + '\n').encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--preflight', action='store_true')
    modes.add_argument('--apply', action='store_true')
    modes.add_argument('--deploy', action='store_true')
    parser.add_argument('--root', help='Existing complete Styvoa project directory')
    args = parser.parse_args()
    manifest, payload, rules_helper, support_lifetime = load_bundle(Path(sys.argv[0]).resolve())
    candidates = [Path(args.root).expanduser()] if args.root else [Path.cwd(), Path.home() / 'styvoa-deploy-12']
    root = next((p.resolve() for p in candidates if (p / 'firebase.json').is_file()), None)
    if root is None:
        stop('Styvoa project not found. Run in the existing project or supply --root with that folder.')
    public, config_bytes = hosting.full_project(root, manifest)
    version, token = hosting.check_live_and_complete(public, manifest, config_bytes)
    request = make_rules_request(token)
    print('Hosting source checked. Checking the current rules and Website Editor permissions…', flush=True)
    checked = rules_helper.run(request)
    plan = plan_rules_files(root, public, config_bytes, checked)
    print('Preflight passed: complete Hosting source; narrowly scoped editor rules; owner/public access checks.', flush=True)
    print('One existing admin panel. No billing, Functions, indexes, payment settings, orders or products are changed.', flush=True)
    print('New rules cover published website appearance, private owner drafts and owner revision history only.', flush=True)
    if args.preflight:
        print('PREFLIGHT ONLY: no local files or live website/rules/data changed.')
        return

    if hosting.current_release(token) != version or rules_helper.read_current(request)['rulesetName'] != checked['before_ruleset_name']:
        stop('The live release or rules changed during preflight. Re-run against the latest source.')
    if (root / 'firebase.json').read_bytes() != config_bytes:
        stop('Project configuration changed during preflight.')
    rule_now = plan['path'].read_bytes() if plan['path'].exists() else None
    if rule_now != plan['local_before']:
        stop('Local rules changed during preflight.')
    # Repeat the source check to protect edits made while remote gates ran.
    hosting.full_project(root, manifest)
    backup = Path(tempfile.mkdtemp(prefix='styvoa-before-website-editor-v35-', dir=Path.home()))
    changes = {name: content for name, content in payload.items()
               if not (public / name).exists() or (public / name).read_bytes() != content}
    receipt = {'project': str(root), 'public': str(public), 'previousHostingVersion': version,
               'previousRuleset': checked['before_ruleset_name'], 'rulesPath': plan['relative'],
               'rulesPreviouslyLocal': plan['local_before'] is not None,
               'rulesBeforeSha256': checked['before_sha256'], 'rulesAfterSha256': checked['after_sha256'],
               'configChanged': plan['config_after'] != config_bytes, 'files': manifest['files'],
               'rulesCheck': checked['test_report'], 'deployCompleted': False}
    (backup / 'firebase.json').write_bytes(config_bytes)
    (backup / 'active-firestore-before.rules').write_bytes(plan['active_before'])
    if plan['local_before'] is not None:
        (backup / 'local-firestore-before.rules').write_bytes(plan['local_before'])
    write_receipt(backup, receipt)
    for name in changes:
        source = public / name
        if source.exists():
            saved = backup / 'public' / name
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, saved)
    for name, content in changes.items():
        replace_file(public / name, content)
    replace_file(plan['path'], plan['after'])
    if plan['config_after'] != config_bytes:
        replace_file(root / 'firebase.json', plan['config_after'])
    print('Applied ' + str(len(changes)) + ' website files and the additive editor rules. Backup: ' + str(backup), flush=True)
    if args.apply:
        print('LOCAL SOURCE APPLIED. Nothing was deployed; use this package with --deploy when ready.')
        return

    if hosting.current_release(token) != version or rules_helper.read_current(request)['rulesetName'] != checked['before_ruleset_name']:
        stop('A new live release appeared before deployment. Local backup retained; no deploy was started.')
    if (root / 'firebase.json').read_bytes() != plan['config_after'] or plan['path'].read_bytes() != plan['after']:
        stop('Prepared project files changed before deployment. No deploy was started.')
    for name, content in payload.items():
        if (public / name).read_bytes() != content:
            stop('Prepared website file changed before deployment: ' + name)
    selection = 'firestore:rules,hosting' if checked['changed'] else 'hosting'
    command = ['firebase', 'deploy', '--only', selection, '--project', 'styvoa', '--non-interactive']
    print('Running: ' + ' '.join(command), flush=True)
    result = subprocess.run(command, cwd=root)
    if result.returncode:
        stop('Firebase deployment did not complete. It may have published one component; source/backup are retained. Check the CLI output before retrying.')
    receipt['deployCompleted'] = True
    write_receipt(backup, receipt)
    active_after = rules_helper.read_current(request)
    actual_rules = active_after['source'].get('files', [])
    if len(actual_rules) != 1 or hosting.digest(actual_rules[0].get('content', '').encode()) != checked['after_sha256']:
        stop('Firebase finished but active rules do not match the reviewed editor rules. Check the deployment before using Publish.')
    receipt['rulesVerified'] = True
    receipt['activeRuleset'] = active_after['rulesetName']
    write_receipt(backup, receipt)

    def verify(item):
        name, row = item
        url = SITE + '/' + urllib.parse.quote(name, safe='/') + '?sty_editor_verify=' + str(time.time_ns())
        return name if hosting.digest(hosting.get_bytes(url)) != row['after'] else None
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        mismatches = [name for name in pool.map(verify, manifest['files'].items()) if name]
    if mismatches:
        stop('Hosting released but file verification did not match: ' + ', '.join(mismatches[:5]))
    receipt['publicFilesVerified'] = True
    write_receipt(backup, receipt)
    print('WEBSITE EDITOR DEPLOYED: Hosting files and active editor rules verified.', flush=True)
    print('Open https://styvoa.web.app/admin.html → sign in → Website Editor.', flush=True)
    print('Save draft and Preview first. Publish applies changes; Restore creates a new revision.', flush=True)
    print('No appearance settings were automatically published. Existing website defaults remain until you choose changes.', flush=True)
    print('Separate Google Apps Script pages and the existing PayU email limitation are outside this editor.', flush=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        stop(type(error).__name__ + ': ' + str(error))