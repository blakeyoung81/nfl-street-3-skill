#!/usr/bin/env python3
"""Refuse anything that must not go to GitHub: game files, pictures, secrets, personal details. Run by publish.sh and before every commit.
Private words (names, places) are read from .git/info/private-words, one per line. That list never leaves this computer."""
import os, re, subprocess, sys
H = os.path.dirname(os.path.realpath(__file__)); os.chdir(H)
OK = {'.md', '.py', '.sh', '.java', '.tsv', '.c', ''}; bad = []
files = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], capture_output=True, text=True, check=True).stdout.split('\0')
g = subprocess.run(['git', 'rev-parse', '--git-path', 'info/private-words'], capture_output=True, text=True).stdout.strip()
if not os.path.exists(g): sys.exit(f'check: {g} is missing, so personal details could not be checked. Nothing was published.')
words = [w.strip() for w in open(g) if w.strip()]
RE = [('home folder path', r'/Users/\w+'), ('email', r'[\w.+-]+@(?!openjdk)[\w-]+\.(com|net|org|edu)\b'), ('key or token', r'sk-[A-Za-z0-9_-]{20,}|gh[po]_\w{30,}|github_pat_|AKIA[0-9A-Z]{16}|AIza[\w-]{30,}|BEGIN [A-Z ]*PRIVATE KEY'),
      ('network address', r'\b(?:192\.168|10\.\d+|100\.\d+)\.\d+\.\d+\b'), ('decompiled code', r'\bFUN_[0-9a-f]{8}\s*\(|\bundefined[1248]\b')]
for f in filter(None, files):
    if not os.path.exists(f): continue
    if os.path.splitext(f)[1] not in OK: bad.append((f, 0, 'file type not allowed')); continue
    if os.path.getsize(f) > 300_000: bad.append((f, 0, 'too big for notes or a script')); continue
    try: t = open(f, encoding='utf8').read()
    except UnicodeDecodeError: bad.append((f, 0, 'not text')); continue
    for i, l in enumerate(t.split('\n'), 1):
        for n, r in RE:
            if re.search(r, l) and f != 'check.py': bad.append((f, i, n))
        for w in words:
            if re.search(r'(?<![A-Za-z])' + re.escape(w) + r'(?![A-Za-z])', l.replace('blakeyoung81', ''), re.I) and f != 'refresh.py': bad.append((f, i, 'private word'))
for b in bad: print('%s:%d  %s' % b)
sys.exit('check: nothing was published. Fix the lines above.' if bad else 0)
