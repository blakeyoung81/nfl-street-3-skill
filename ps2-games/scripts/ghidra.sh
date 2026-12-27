#!/bin/bash
# Decompile a PS2 program to C with Ghidra and the Emotion Engine extension. Install steps: references/tools.md.
#
#   ghidra.sh import NAME PROGRAM [GP]     analyse once (about 2 minutes) and write every function to C
#   ghidra.sh export NAME [NAMES.tsv]      write it again, after adding names
#   ghidra.sh show   NAME ADDRESS...       print functions; any address inside one will do (instant)
#   ghidra.sh grep   NAME REGEX            which functions contain it, with the lines
#
# PROGRAM is the file taken off the disc (ps2.py get GAME.iso SLUS_123.45 OUT). Results go to $PS2_TOOLS/work/NAME:
# that is game code, so never copy it into git or a skill. PS2_THREADS sets how many cores to use (4).
# Ghidra and Java are looked for in $PS2_TOOLS first; set GHIDRA_INSTALL_DIR and JAVA_HOME if yours are somewhere else.
set -euo pipefail
T=${PS2_TOOLS:-$HOME/ps2-tools}; HERE=$(cd "$(dirname "$0")" && pwd); N=${PS2_THREADS:-4}
[ $# -ge 2 ] || { sed -n '2,12p' "$0"; exit 1; }
cmd=$1 name=$2; shift 2; W=$T/work/$name; mkdir -p "$W" "$T/projects" "$T/home"
headless() {
  local j g; j=$(ls -d "$T"/openjdk*/*/libexec/openjdk.jdk/Contents/Home 2>/dev/null | tail -1 || true); g=$(ls -d "$T"/ghidra/*/libexec 2>/dev/null | tail -1 || true)
  g=${GHIDRA_INSTALL_DIR:-$g}; [ -x "$g/support/analyzeHeadless" ] || { echo "Ghidra not found: set GHIDRA_INSTALL_DIR"; exit 1; }
  [ -z "$j" ] || export JAVA_HOME=$j
  export GHIDRA_HEADLESS_MAXMEM=6G
  export JAVA_TOOL_OPTIONS="-Dapplication.settingsdir=$T/home -Dapplication.cachedir=$T/home/cache"
  nice -n 10 "$g/support/analyzeHeadless" "$T/projects" "$name" "$@" -max-cpu "$N" >"$W/log.txt" 2>&1 \
    || { tail -30 "$W/log.txt"; exit 1; }
  grep -E "decompiled [0-9]+ of|ERROR|no function made|nothing at" "$W/log.txt" | cut -c1-300 || true
}
case $cmd in
  import) p=$1; gp=${2:--}; echo "$gp" >"$W/gp"
    headless -import "$p" -overwrite -scriptPath "$HERE/ghidra" -postScript Ps2Export.java "$W" "$N" "$gp" - ;;
  export) headless -process -noanalysis -scriptPath "$HERE/ghidra" -postScript Ps2Export.java "$W" "$N" "$(cat "$W/gp")" "${1:--}" ;;
  show) python3 - "$W" "$@" <<'P'
import sys, bisect, re
w=sys.argv[1]; f=[l.rstrip('\n').split('\t') for l in open(w+'/functions.tsv')]; f=sorted((int(a,16),n,int(z)) for a,n,z in f if re.fullmatch('[0-9a-f]+',a))
t=open(w+'/all.c').read()
done=set()
for q in sys.argv[2:]:
    x=int(q,16); i=bisect.bisect([a for a,_,_ in f],x)-1; a,n,z=f[i]
    if x>=a+max(z,4): print(f'// {q}: not inside a known function (nearest is {n} at {a:#x}, {z} bytes)'); continue
    if a in done: continue
    done.add(a); s=t.index(f'// ==== {n} @ {a:08x} ===='); e=t.find('\n// ==== ',s+5); print(t[s:e if e>0 else None])
P
  ;;
  grep) python3 - "$W/all.c" "$1" <<'P'
import sys, re
r=re.compile(sys.argv[2]); h=''; shown=False
for l in open(sys.argv[1]):
    if l.startswith('// ==== '): h=l; shown=False
    elif r.search(l):
        if not shown: print(h,end=''); shown=True
        print('    '+l,end='')
P
  ;;
  *) sed -n '2,12p' "$0"; exit 1 ;;
esac
