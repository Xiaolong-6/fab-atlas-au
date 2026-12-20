"""Hydrate and archive exact monitoring snapshots without putting them in Git.

The committed manifest is the only mutable pointer. Release assets are immutable
by convention (never use --clobber); the old Git blob is a migration bootstrap.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'data/audit.json'
MANIFEST = ROOT / 'data/audit-manifest.json'
REPO = 'Xiaolong-6/fab-atlas-au'
MAX_BYTES = 64 * 1024 * 1024
HEX64 = re.compile(r'[0-9a-f]{64}')
HEX40 = re.compile(r'[0-9a-f]{40}')
TAG = re.compile(r'audit-archive-[0-9]{4}(?:-[0-9a-f]{16})?')


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def snapshot_metadata(raw):
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError('Audit snapshot size is invalid')
    data = json.loads(raw)
    runs = data['runs']
    if (not isinstance(runs, list) or not 1 <= len(runs) <= 52
            or not isinstance(data['sources'], dict)
            or not isinstance(data['supplementarySources'], dict)
            or data['monitor']['at'] != runs[0]['at']
            or not isinstance(data['monitor']['at'],str)
            or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T[^\s]+',data['monitor']['at'])):
        raise ValueError('Incomplete monitoring snapshot')
    return dict(schemaVersion=1, sha256=hashlib.sha256(raw).hexdigest(),
                bytes=len(raw), monitorAt=data['monitor']['at'], runs=len(runs))


def validate_manifest(m):
    if (set(m) != {'schemaVersion','sha256','bytes','monitorAt','runs','storage'}
            or type(m['schemaVersion']) is not int or m['schemaVersion'] != 1
            or not isinstance(m['sha256'], str) or not HEX64.fullmatch(m['sha256'])
            or type(m['bytes']) is not int or not 0 < m['bytes'] <= MAX_BYTES
            or type(m['runs']) is not int or not 1 <= m['runs'] <= 52
            or not isinstance(m['monitorAt'], str)
            or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T[^\s]+', m['monitorAt'])):
        raise ValueError('Invalid audit manifest')
    s = m['storage']
    if not isinstance(s,dict):
        raise ValueError('Invalid audit storage descriptor')
    if s.get('kind') == 'git':
        if (set(s) != {'kind','commit','blob'}
                or not HEX40.fullmatch(s['commit']) or not HEX40.fullmatch(s['blob'])):
            raise ValueError('Invalid pinned Git bootstrap')
    elif s.get('kind') == 'release':
        if (set(s) != {'kind','tag','asset'} or not TAG.fullmatch(s['tag'])
                or s['asset'] != asset_name(m)):
            raise ValueError('Invalid release asset identity')
    else:
        raise ValueError('Unknown audit storage backend')
    return m


def asset_name(m):
    return 'audit-' + m['sha256'] + '.json.gz'


def check_payload(raw, m):
    if len(raw) != m['bytes'] or hashlib.sha256(raw).hexdigest() != m['sha256']:
        raise ValueError('Audit size or SHA-256 mismatch; refusing to use snapshot')
    if snapshot_metadata(raw) != {k: v for k, v in m.items() if k != 'storage'}:
        raise ValueError('Audit snapshot metadata mismatch')
    return raw


def decode_asset(compressed, m):
    if not 0 < len(compressed) <= MAX_BYTES:
        raise ValueError('Archive asset size is invalid')
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
        raw = stream.read(m['bytes'] + 1)
    return check_payload(raw, m)


def http_read(url, limit):
    with urlopen(Request(url, headers={'User-Agent':'FabAtlasAU-audit-store/1'}), timeout=60) as response:
        raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('Remote snapshot exceeds size limit')
    return raw


def git_payload(m):
    s = m['storage']
    if shutil.which('git'):
        result = subprocess.run(['git','cat-file','blob',s['blob']], cwd=ROOT,
                                capture_output=True, timeout=30)
        if result.returncode == 0:
            return check_payload(result.stdout, m)
    # Source archives and shallow clones can still obtain the exact pinned blob.
    raw = http_read(f"https://raw.githubusercontent.com/{REPO}/{s['commit']}/data/audit.json", m['bytes'])
    return check_payload(raw, m)


def gh(*args, check=True):
    return subprocess.run(['gh', *args], cwd=ROOT, capture_output=True,
                          check=check, timeout=180)


def fetch_asset(tag, name):
    if os.environ.get('GH_TOKEN') and shutil.which('gh'):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / name
            result = gh('release','download',tag,'--repo',REPO,'--pattern',name,
                        '--output',str(path),check=False)
            if result.returncode == 0:
                if path.stat().st_size > MAX_BYTES:
                    raise ValueError('Archive asset exceeds size limit')
                return path.read_bytes()
    # Public read-only recovery, including source ZIP users and tokenless clones.
    return http_read(f'https://github.com/{REPO}/releases/download/{tag}/{name}', MAX_BYTES)


def load_payload(m):
    validate_manifest(m)
    s = m['storage']
    if s['kind'] == 'git':
        return git_payload(m)
    return decode_asset(fetch_asset(s['tag'], s['asset']), m)


def restore(manifest=MANIFEST, audit=AUDIT, *, replace=False):
    m = validate_manifest(json.loads(manifest.read_text()))
    if audit.exists():
        try:
            check_payload(audit.read_bytes(), m)
        except ValueError:
            if not replace:
                raise ValueError('Local audit differs from manifest; preserve it or explicitly use restore --replace') from None
        else:
            print(f"Audit already verified: {m['sha256']} ({m['runs']} runs)")
            return m
    raw = load_payload(m)
    atomic_write(audit, raw)
    print(f"Audit restored: {m['sha256']} ({m['runs']} runs)")
    return m


def release_info(tag):
    response = gh('api',f'repos/{REPO}/releases/tags/{tag}',check=False)
    if response.returncode == 0:
        return json.loads(response.stdout)
    if b'HTTP 404' in response.stderr:
        return None
    raise RuntimeError(f'Cannot inspect audit archive release {tag}')


def publish_asset(raw, m):
    """Upload once and independently download to verify. Never replace an asset."""
    name = asset_name(m)
    tag = 'audit-archive-' + m['monitorAt'][:4]
    info = release_info(tag)
    # Immutable-release settings can prohibit adding new files to a published
    # annual archive. A deterministic per-digest release is the safe fallback.
    if info and (info.get('immutable') or len(info['assets']) >= 900) and name not in {a['name'] for a in info['assets']}:
        tag += '-' + m['sha256'][:16]
        info = release_info(tag)
    if info and (info.get('draft') or not info.get('prerelease')):
        raise RuntimeError(f'Refusing to modify unrelated release {tag}')
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / name
        path.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
        if info is None:
            head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
            gh('release','create',tag,str(path),'--repo',REPO,'--target',head,
               '--prerelease','--latest=false','--title',f'Fab Atlas monitoring archive {tag}',
               '--notes','Content-addressed gzip snapshots of published monitoring evidence. '
               'Do not delete or replace assets referenced by audit manifests. Not a software release.')
        elif name not in {a['name'] for a in info['assets']}:
            gh('release','upload',tag,str(path),'--repo',REPO)
        # Reuse an existing asset only if its decompressed bytes agree exactly.
        pointer = dict(m, storage={'kind':'release','tag':tag,'asset':name})
        check_payload(decode_asset(fetch_asset(tag,name),pointer), pointer)
    return pointer


def archive(manifest=MANIFEST, audit=AUDIT):
    old = validate_manifest(json.loads(manifest.read_text()))
    raw = audit.read_bytes()
    m = snapshot_metadata(raw)
    if old['storage']['kind'] == 'release' and old['sha256'] == m['sha256']:
        check_payload(raw, old)
        # The production restore already verified the previous pointer. Confirm
        # its remote availability as well, even when no new audit was collected.
        load_payload(old)
        print('Audit unchanged; no duplicate asset or manifest commit')
        return old
    # Refuse to move the pointer if its previous snapshot cannot be recovered.
    load_payload(old)
    pointer = validate_manifest(publish_asset(raw, m))
    check_payload(raw, pointer)
    atomic_write(manifest, (json.dumps(pointer, indent=2)+'\n').encode())
    print(f"Archived {pointer['storage']['asset']} in {pointer['storage']['tag']} ({m['bytes']} uncompressed bytes)")
    return pointer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    get = sub.add_parser('restore',help='Hydrate and verify the snapshot pinned by Git')
    get.add_argument('--replace',action='store_true',help='Explicitly discard a different local audit')
    sub.add_parser('archive',help='Production only: upload and verify an immutable asset before advancing the manifest')
    args = parser.parse_args()
    if args.command == 'restore':
        restore(replace=args.replace)
    else:
        if not os.environ.get('GH_TOKEN'):
            parser.error('archive requires the production workflow GH_TOKEN')
        from monitoring.verify import verify
        verify(json.loads(AUDIT.read_bytes()), json.loads((ROOT/'data/facilities.json').read_text()))
        archive()


if __name__ == '__main__':
    main()
