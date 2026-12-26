#!/usr/bin/env python3
"""Refresh the copied files listed in copies.tsv. Does nothing for sources that aren't on this computer."""
import os, re
H = os.path.dirname(os.path.realpath(__file__))
ROOT = {'P': os.environ.get('NFLS3_PROJECT') or os.path.expanduser('~/Desktop/Coding/NFL-Street-3'), 'S': os.path.expanduser('~/.claude/skills/ps2')}
WORDS = [(r'Tools named here are in `~/Desktop/Coding/NFL-Street-3/world/tools` unless a path is given\.', 'Tools named here are in `tools/` when listed in tools-here.md; the rest belong to the separate mod project.'), (r"Checked (.*?) on Blake's Mac \(Apple silicon\)", r'Checked \1 on an Apple silicon Mac'), (r"Blake's real emulator", 'the everyday emulator'), (r"Blake's own copy", 'Your own copy'),
         (r"Blake's decision", "the owner's decision"), (r'~/\.claude/skills/ps2/scripts/', 'scripts/'), (r"the ps2 skill's nfl-street-3-rules\.md", 'references/rules.md'),
         (r'references/tools\.md', 'references/ps2-tools.md'), (r'\(tools\.md\)', '(ps2-tools.md)'), (r'nfl-street-3-(code|rules)\.md', r'\1.md'), (r'nfl-street-3\.md', 'layout.md'),
         (r'(?m)^- Realistic modelling: also use the `ivy-hyperreal` skill\.\n?', '')]
for l in open(H + '/copies.tsv'):
    if l.startswith('#') or not l.strip(): continue
    src, dst = l.rstrip('\n').split('\t')[:2]; a = os.path.join(ROOT[src[0]], src[2:]); b = os.path.join(H, dst)
    if not os.path.exists(a): print('no source, left as it is:', src); continue
    t = open(a).read()
    for x, y in WORDS: t = re.sub(x, y, t)
    if not os.path.exists(b) or open(b).read() != t:
        os.makedirs(os.path.dirname(b), exist_ok=True); open(b, 'w').write(t); os.chmod(b, os.stat(a).st_mode & 0o777); print('refreshed', dst)
