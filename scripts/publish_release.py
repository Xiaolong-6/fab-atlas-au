"""Publish the deployed snapshot once, leaving existing tags and releases untouched."""
import json
import re
import subprocess
import sys

from scripts.audit_store import REPO, ROOT, HEX40, gh, release_info
from scripts.versioning import META


def version_number(tag):
    if not re.fullmatch(r'v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}', tag):
        raise ValueError(f'Expected a stable vMAJOR.MINOR.PATCH tag, got {tag!r}')
    return tuple(map(int, tag[1:].split('.')))


def tag_target(tag):
    result = gh('api', f'repos/{REPO}/git/ref/tags/{tag}', check=False)
    if result.returncode == 0:
        return json.loads(result.stdout)['object']['sha']
    if b'HTTP 404' in result.stderr:
        return None
    raise RuntimeError(f'Cannot inspect tag {tag}')


def publish(snapshot):
    if not HEX40.fullmatch(snapshot) or snapshot != subprocess.check_output(
        ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True
    ).strip():
        raise ValueError('The release checkout must match the deployed snapshot')

    tag = 'v' + META['version']
    latest = json.loads(gh('api', f'repos/{REPO}/releases/latest').stdout)['tag_name']
    if version_number(tag) <= version_number(latest):
        print(f'{tag} is no newer than the latest stable release {latest}. Skipping.')
        return
    if release_info(tag) is not None:
        print(f'Existing release {tag} left unchanged.')
        return
    if tag_target(tag) is not None:
        raise RuntimeError(f'Existing tag {tag} has no matching published release. Review it manually.')

    title = 'Fab Atlas Australia ' + tag.upper()
    notes = 'docs/RELEASE.md'
    heading, _, body = (ROOT / notes).read_text(encoding='utf-8').partition('\n')
    if heading.strip() != '# ' + title or not body.strip():
        raise ValueError(f'{notes} must include the {title} heading and release notes')

    result = gh('release', 'create', tag, '--repo', REPO, '--target', snapshot,
                '--title', 'Fab Atlas Australia ' + tag, '--notes-file', notes)
    if tag_target(tag) != snapshot:
        raise RuntimeError(f'{tag} does not resolve to the deployed snapshot')
    print(result.stdout.decode().strip())


if __name__ == '__main__':
    publish(sys.argv[1])
