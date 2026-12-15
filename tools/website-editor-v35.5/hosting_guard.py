"""Apply reviewed Styvoa storefront changes to the existing complete project."""
from pathlib import Path
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import urllib.error
import socket
import zipfile

SITE = 'https://styvoa.web.app'
API = 'https://firebasehosting.googleapis.com/v1beta1/'


def stop(message):
    raise SystemExit('STOP: ' + message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get_bytes(url, token=None):
    headers = {'Cache-Control': 'no-cache'}
    if token:
        if urllib.parse.urlsplit(url).hostname != 'firebasehosting.googleapis.com':
            stop('Unexpected authenticated API destination.')
        headers['Authorization'] = 'Bearer ' + token
    opener = urllib.request.build_opener(NoRedirect()) if token else urllib.request.build_opener()
    request = urllib.request.Request(url, headers=headers)
    for attempt in range(3):
        try:
            with opener.open(request, timeout=35) as response:
                return response.read()
        except urllib.error.URLError as error:
            if not isinstance(error.reason, socket.gaierror):
                raise
            if attempt == 2:
                stop('DNS lookup failed after three read-only attempts for ' +
                     urllib.parse.urlsplit(url).hostname + '. No files or rules changed.')
            print('Temporary DNS lookup error for Hosting API. Retrying read-only check...', flush=True)
            time.sleep(attempt + 1)


def api(path, token):
    return json.loads(get_bytes(API + path, token))


def current_release(token):
    rows = api('sites/styvoa/channels/live/releases?pageSize=1', token).get('releases', [])
    if not rows or rows[0].get('type') == 'SITE_DISABLE':
        stop('No active Styvoa Hosting release found.')
    name = rows[0].get('version', {}).get('name', '')
    if not name.startswith('sites/styvoa/versions/') or '..' in name:
        stop('Unexpected Hosting release.')
    return name


def live_files(version, token):
    rows, cursor, seen = {}, '', set()
    while True:
        path = version + '/files?pageSize=1000&status=ACTIVE'
        if cursor:
            path += '&pageToken=' + urllib.parse.quote(cursor, safe='')
        data = api(path, token)
        for row in data.get('files', []):
            name, sha = row.get('path', ''), row.get('hash', '')
            if not name.startswith('/') or '..' in Path(name).parts or len(sha) != 64:
                stop('Unexpected live file inventory.')
            rows[name.lstrip('/')] = sha
        cursor = data.get('nextPageToken', '')
        if not cursor:
            return rows
        if cursor in seen:
            stop('Unexpected inventory pagination.')
        seen.add(cursor)


def full_project(root, manifest):
    config_path = root / 'firebase.json'
    if not config_path.is_file() or config_path.is_symlink():
        stop('Run from your existing Styvoa project, or add --root "$HOME/styvoa-deploy-12".')
    config_bytes = config_path.read_bytes()
    config = json.loads(config_bytes)
    hosting = config.get('hosting')
    if not isinstance(hosting, dict) or hosting.get('target') or hosting.get('site', 'styvoa') != 'styvoa':
        stop('Expected the existing single Styvoa Hosting configuration. No config was changed.')
    if hosting.get('predeploy') or hosting.get('postdeploy'):
        stop('This focused static patch cannot run unreviewed Hosting deploy hooks. No files changed.')
    if not isinstance(hosting.get('public'), str):
        stop('This package requires an existing static public directory.')
    public = (root / hosting['public']).resolve()
    if not public.is_relative_to(root) or (root / hosting['public']).is_symlink():
        stop('Unexpected public directory. No files changed.')
    if Path.home().resolve().is_relative_to(public):
        stop('The public directory includes the home/backup folder. No files changed.')
    for name, row in manifest['files'].items():
        path = public / name
        if path.is_symlink() or any(p.is_symlink() for p in path.parents if p != root):
            stop('Unexpected source symlink: ' + name)
        if path.exists():
            actual = digest(path.read_bytes())
            allowed = {row['after']}
            if row['before']:
                allowed.add(row['before'])
            if actual not in allowed:
                stop('Source differs from the reviewed live site: ' + name + '. Newer changes were not overwritten.')
        elif row['before']:
            stop('Missing existing source file: ' + name + '. Do not use a partial website folder.')
    return public, config_bytes


def static_hosting_config(hosting):
    """The CLI's documented static fields, expressed as Hosting API config."""
    result = {}
    def pattern(row):
        source = row.get('source', row.get('glob'))
        regex = row.get('regex')
        if bool(source) == bool(regex):
            stop('Unsupported or missing Hosting URL pattern.')
        return {'glob': source} if source else {'regex': regex}
    if hosting.get('headers'):
        result['headers'] = [{**pattern(row), 'headers': {h['key']: h['value'] for h in row.get('headers', [])}} for row in hosting['headers']]
    if hosting.get('redirects'):
        result['redirects'] = [{**pattern(row), 'location': row['destination'], 'statusCode': row.get('type', 301)} for row in hosting['redirects']]
    if hosting.get('rewrites'):
        if any('destination' not in row for row in hosting['rewrites']):
            stop('Non-static Hosting rewrites need separate review. No files changed.')
        result['rewrites'] = [{**pattern(row), 'path': row['destination']} for row in hosting['rewrites']]
    for key in ['cleanUrls', 'appAssociation', 'i18n']:
        if key in hosting:
            result[key] = hosting[key]
    if 'trailingSlash' in hosting:
        result['trailingSlashBehavior'] = 'ADD' if hosting['trailingSlash'] else 'REMOVE'
    return result


def normalize_hosting_config(config):
    result = {k: v for k, v in config.items() if v not in (None, [], {})}
    if result.get('cleanUrls') is False:
        result.pop('cleanUrls')
    if result.get('appAssociation') == 'AUTO':
        result.pop('appAssociation')
    if result.get('trailingSlashBehavior') == 'TRAILING_SLASH_BEHAVIOR_UNSPECIFIED':
        result.pop('trailingSlashBehavior')
    for row in result.get('redirects', []):
        row.setdefault('statusCode', 301)
    return result


def deployable_names(public, ignore, additional):
    """Use the installed Firebase CLI's own matcher, including default ignores."""
    executable = shutil.which('firebase')
    if not executable or not shutil.which('node'):
        stop('The Firebase CLI and Node.js must be available in the existing Cloud Shell.')
    binary = Path(executable).resolve()
    module = None
    for parent in binary.parents:
        package = parent / 'package.json'
        candidate = parent / 'lib' / 'listFiles.js'
        if package.is_file() and candidate.is_file():
            if json.loads(package.read_text()).get('name') == 'firebase-tools':
                module = candidate
                break
    if module is None:
        stop('The installed Firebase CLI file matcher could not be located. No files changed.')
    paths = list(public.rglob('*'))
    if any(p.is_symlink() for p in paths):
        stop('Public source contains symlinks. No files changed.')
    existing = {p.relative_to(public).as_posix() for p in paths if p.is_file()}
    with tempfile.TemporaryDirectory(prefix='styvoa-file-check-') as temporary:
        check_root = Path(temporary)
        for name in existing | set(additional):
            path = check_root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        script = "const fs=require('fs');const list=require(process.argv[1]).listFiles;const x=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(list(x.public,x.ignore)));"
        result = subprocess.run(['node', '-e', script, str(module)], input=json.dumps({'public': temporary, 'ignore': ignore}), capture_output=True, text=True, timeout=30)
        if result.returncode:
            stop('Could not verify Firebase deploy-file selection. No files changed.')
        return set(json.loads(result.stdout))


def check_live_and_complete(public, manifest, config_bytes):
    if not shutil.which('gcloud'):
        stop('Use the same signed-in Google Cloud Shell as your existing Styvoa project.')
    login = subprocess.run(['gcloud', 'auth', 'print-access-token'], capture_output=True, text=True, timeout=30)
    if login.returncode or not login.stdout.strip():
        stop('Cloud Shell authentication is unavailable. No files or billing changed.')
    token = login.stdout.strip()
    version = current_release(token)
    local_config = static_hosting_config(json.loads(config_bytes)['hosting'])
    deployed_config = api(version, token).get('config', {})
    if normalize_hosting_config(local_config) != normalize_hosting_config(deployed_config):
        stop('Local Hosting routes/headers/settings differ from the deployed site. Publishing them would include unrelated changes.')
    inventory = live_files(version, token)
    # Hosting serves these initialization URLs; they are not local site assets.
    if any(name.startswith('__/') for name in manifest['files']):
        stop('Package must not modify Firebase-reserved URLs.')
    managed_init = {'__/firebase/init.js', '__/firebase/init.json'}
    inventory = {name: sha for name, sha in inventory.items() if name not in managed_init}
    # Use the CLI's actual deploy-file selection, not a similar Python glob matcher.
    ignore = json.loads(config_bytes)['hosting'].get('ignore', [])
    if not isinstance(ignore, list) or any(not isinstance(p, str) for p in ignore):
        stop('Unexpected Hosting ignore configuration.')
    deployable = deployable_names(public, ignore, manifest['files'])
    required = set(inventory) | set(manifest['files'])
    omitted = required - deployable
    if omitted:
        stop('Hosting ignore rules would omit live or changed files: ' + ', '.join(sorted(omitted)[:5]))
    extra = sorted(deployable - required)
    if extra:
        stop('Unpublished files would also be deployed: ' + ', '.join(extra[:5]) + '. Review these separately first.')
    missing = [name for name in inventory if not (public / name).is_file()]
    if missing:
        stop('This is not the complete deployed source. Missing: ' + ', '.join(missing[:5]) + '. No files changed.')
    # Check all untouched public files against Hosting's compressed content hash.
    # If zlib versions differ, compare the actual public bytes instead.
    mismatches = []
    for name, remote_hash in inventory.items():
        path = public / name
        if path.is_symlink() or not path.resolve().is_relative_to(public) or any(p.is_symlink() for p in path.parents if p.is_relative_to(public)):
            stop('Unsafe existing source path: ' + name)
        if name in manifest['files']:
            continue
        data = path.read_bytes()
        if digest(gzip.compress(data, compresslevel=9, mtime=0)) != remote_hash:
            mismatches.append((name, digest(data)))

    def verify_unchanged(item):
        name, expected = item
        return name if digest(get_bytes(SITE + '/' + urllib.parse.quote(name, safe='/') + '?styvoa_source_check=35')) != expected else None

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        different = [name for name in pool.map(verify_unchanged, mismatches) if name]
    if different:
        stop('Untouched source differs from live: ' + ', '.join(different[:5]) + '. Deploying would publish unrelated changes.')

    def check_reviewed(item):
        name, row = item
        if not row['before'] and name not in inventory:
            return None
        actual = digest(get_bytes(SITE + '/' + urllib.parse.quote(name, safe='/') + '?styvoa_source_check=35'))
        return name if actual not in {row['before'], row['after']} else None

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        different = [name for name in pool.map(check_reviewed, manifest['files'].items()) if name]
    if different:
        stop('Live site has newer changes: ' + ', '.join(different[:5]) + '. Nothing overwritten.')
    return version, token
