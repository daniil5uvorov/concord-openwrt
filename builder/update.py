"""Resolve a stable Concord release to an immutable commit before building."""
import json
from pathlib import Path
import re
import subprocess
import sys

UPSTREAM_REPO = 'concord-net/concord'


def version(tag):
    match = re.fullmatch(r'v(\d+)\.(\d+)\.(\d+)(?:\+(\d+))?', tag)
    if not match:
        raise ValueError(f'not a stable release: {tag!r}')
    return tuple(int(part or 0) for part in match.groups())


def next_tag(tag):
    major, minor, patch, _ = version(tag)
    return f'v{major}.{minor}.{patch+1}'


def pin(source, tag, sha):
    if not re.fullmatch('[a-f0-9]{40}', sha):
        raise ValueError('invalid revision')
    old = re.search(r'^REV = "([a-f0-9]{40})"$', source, re.M)[1]
    previous = re.search(r'^UPSTREAM = "(.*?)"$', source, re.M)[1]
    if previous:
        if previous == tag and sha != old:
            raise ValueError('upstream tag moved')
        if version(tag) <= version(previous):
            return None
    version(tag)
    return source.replace(old, sha).replace(f'UPSTREAM = "{previous}"', f'UPSTREAM = "{tag}"')


def api(path):
    return json.loads(subprocess.check_output(['gh', 'api', 'repos/' + path]))


def main():
    release = api(UPSTREAM_REPO + '/releases/latest')
    if release['draft'] or release['prerelease']:
        raise ValueError('not a stable release')
    tag = release['tag_name']
    version(tag)
    sha = api(f'{UPSTREAM_REPO}/commits/{tag}')['sha']
    path = Path('builder/core.py')
    old = path.read_text()
    result = pin(old, tag, sha)
    if result is None:
        print(f'Already tracking {tag} or newer', file=sys.stderr)
        return
    prev = re.search(r'^REV = "(.*?)"$', old, re.M)[1]
    if api(f'{UPSTREAM_REPO}/compare/{prev}...{sha}')['status'] not in ('ahead', 'identical'):
        raise ValueError('upstream history diverged, review required')
    latest = api('daniil5uvorov/concord-openwrt/releases/latest')['tag_name']
    target = next_tag(latest)
    print(f'{tag} at {sha} -> {target}', file=sys.stderr)
    if sys.argv[1:] == ['--apply']:
        path.write_text(result)
        readme = Path('README.md')
        readme.write_text(readme.read_text().replace(prev, sha))
        print(f'tag={target}')
        print(f'upstream={tag}')


if __name__ == '__main__':
    main()
