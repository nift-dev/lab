"""Pinned evidence access for explicit report regeneration, never normal Nift builds.

Only compact rendering datasets live in Labs. Frozen raw data is SHA-checked in
canonical repositories and cached outside the checkout when a generator needs it.
All downloads use a specific pinned commit recorded in the evidence index, never
an arbitrary repository HEAD. Failures are actionable and stop report generation
before any incomplete page can be written.
"""
from pathlib import Path
import json, hashlib, urllib.request, urllib.error, re, shutil, tempfile, os

R = Path(__file__).resolve().parents[1]
INDEX = R / 'content/data/evidence-sources.json'


class EvidenceError(RuntimeError):
    """Raised when canonical evidence cannot be resolved or fails verification."""


def _index_path():
    return Path(os.environ.get('NIFT_LABS_EVIDENCE_INDEX', str(INDEX)))


def sources():
    p = _index_path()
    try:
        return json.loads(p.read_text())
    except Exception as e:
        raise EvidenceError(f'Cannot read evidence index {p}: {e}') from e


def _cache_root(d):
    override = os.environ.get('NIFT_LABS_EVIDENCE_CACHE')
    if override:
        return Path(override)
    return Path(tempfile.gettempdir()) / ('nift-labs-evidence-' + d['evidence_commit'])


def url(item):
    return f'https://github.com/{item["repo"]}/blob/{item["commit"]}/{item["path"]}'


def canonical_url(path):
    d = sources(); key = str(path).replace('\\', '/'); key = key.removeprefix(str(R) + '/')
    return url(d['files'][key]) if key in d['files'] else None


def canonicalize_links(text):
    text = re.sub(r"@(?:path|pathto)\((['\"])(public/[^'\"]+)\1\)",
                  lambda m: canonical_url(m[2]) or m[0], text)
    return re.sub(r'https://lab\.nift\.dev/([^\"\'<>\s]+)',
                  lambda m: canonical_url('public/' + m[1]) or m[0], text)


def _validate_entry(key, item):
    if not isinstance(item, dict):
        raise EvidenceError(f'Evidence index entry for {key} is not an object')
    for field in ('repo', 'commit', 'path', 'sha256', 'origin_sha256'):
        if not isinstance(item.get(field), str) or not item.get(field):
            raise EvidenceError(f'Evidence index entry for {key} is missing {field}')
    if not re.fullmatch(r'[0-9a-f]{40}', item['commit']):
        raise EvidenceError(
            f'Evidence index entry for {key} has invalid pinned revision {item["commit"]!r}; '
            'expected a 40-character lowercase Git commit SHA, never a branch or tag')


def fetch_file(relpath):
    """Return a local path to one indexed evidence file, verifying its SHA-256.

    The file is resolved from its immutable pinned commit. Existing cached or local
    copies are accepted only when their bytes match the recorded SHA-256. No file
    is ever written into the Labs checkout.
    """
    key = str(relpath).replace('\\', '/').removeprefix(str(R) + '/')
    d = sources()
    item = d['files'].get(key)
    if item is None:
        raise EvidenceError(
            f'No canonical evidence entry for {key}. Add a pinned entry to '
            f'{INDEX.relative_to(R)} before regenerating this report.')
    _validate_entry(key, item)
    expected = item['sha256']
    cache = _cache_root(d) / key
    if cache.exists():
        if hashlib.sha256(cache.read_bytes()).hexdigest() == expected:
            return cache
    local = R.parent / ('nift-experiments/lab-evidence' if item['repo'] == 'nift-experiments/lab-evidence'
                        else item['repo']) / item['path']
    data = None
    if local.exists():
        candidate = local.read_bytes()
        if hashlib.sha256(candidate).hexdigest() == expected:
            data = candidate
    if data is None:
        raw_url = f'https://raw.githubusercontent.com/{item["repo"]}/{item["commit"]}/{item["path"]}'
        try:
            data = urllib.request.urlopen(raw_url, timeout=60).read()
        except urllib.error.HTTPError as e:
            raise EvidenceError(
                f'Unable to retrieve canonical evidence for {key}: HTTP {e.code} from '
                f'{raw_url} (repo {item["repo"]}, pinned commit {item["commit"]}, path {item["path"]}). '
                'Check the pinned revision, repository availability and network access; '
                'no incomplete report was written.') from e
        except Exception as e:
            raise EvidenceError(
                f'Unable to retrieve canonical evidence for {key} from {raw_url}: {e}. '
                'Check network access or provide a verified local evidence checkout; '
                'no incomplete report was written.') from e
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise EvidenceError(
            f'Checksum mismatch for canonical evidence {key}: expected {expected} '
            f'from {item["repo"]}@{item["commit"]}:{item["path"]}, got {actual}. '
            'Refusing to consume corrupted or wrong evidence; no incomplete report was written.')
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(data)
    return cache


def data_root(prefix):
    """Materialize exact frozen inputs under a prefix outside Labs, with verified hashes."""
    d = sources()
    cache = _cache_root(d) / prefix
    cache.mkdir(parents=True, exist_ok=True)
    for key in d['files']:
        if key.startswith(prefix.rstrip('/') + '/'):
            fetch_file(key)
    localroot = R / prefix
    if localroot.exists():
        for p in localroot.rglob('*'):
            if p.is_file() and str(p.relative_to(R)) not in d['files']:
                dest = cache / p.relative_to(localroot)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, dest)
    return cache
