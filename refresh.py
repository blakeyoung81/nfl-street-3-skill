#!/usr/bin/env python3
"""Refresh the scripts that are copied from the mod project. Which ones, and what wording to change, stands in .git/info/copies.tsv and
.git/info/replacements.json. Both stay on the owner's computer; without them nothing is copied. Does nothing for sources that are missing."""
import json, os, re, subprocess
H = os.path.dirname(os.path.realpath(__file__))
ROOT = {'P': os.environ.get('NFLS3_PROJECT') or os.path.expanduser('~/Desktop/Coding/NFL-Street-3'),
        'S': os.environ.get('SLUG_PROJECT') or os.path.expanduser('~/Desktop/Coding/SlugFest')}
R = subprocess.run(['git', '-C', H, 'rev-parse', '--path-format=absolute', '--git-path', 'info/replacements.json'], capture_output=True, text=True).stdout.strip()
if not os.path.exists(R): raise SystemExit('no wording list on this computer, so the copies are left as they are')
WORDS = json.load(open(R))
for l in open(os.path.join(os.path.dirname(R), 'copies.tsv')):
    if l.startswith('#') or not l.strip(): continue
    src, dst = l.rstrip('\n').split('\t')[:2]; a = os.path.join(ROOT[src[0]], src[2:]); b = os.path.join(H, dst)
    if not os.path.exists(a): print('no source, left as it is:', src); continue
    t = open(a).read()
    for x, y in WORDS: t = re.sub(x, y, t)
    if not os.path.exists(b) or open(b).read() != t:
        os.makedirs(os.path.dirname(b), exist_ok=True); open(b, 'w').write(t); os.chmod(b, os.stat(a).st_mode & 0o777); print('refreshed', dst)
