#!/bin/bash
# Make a private, muted copy of PCSX2 for testing. Your own copy, settings and memory cards are only read.
# usage: test_emulator.sh NAME FOLDER PORT        example: test_emulator.sh MaddenTest ~/x/work/emu 28071
# PORT: any number from 28020 up that no other emulator uses. Mac only; elsewhere do the same steps by hand (references/emulator.md).
set -euo pipefail
[ $# = 3 ] || { sed -n 2,5p "$0"; exit 1; }
N=$1; mkdir -p "$2"; D=$(cd "$2" && pwd); P=$3; SRC=/Applications/PCSX2.app; REAL="$HOME/Library/Application Support/PCSX2"
A="$D/$N.app"; H="$D/home"; T="$H/Library/Application Support/PCSX2"
[ ! -e "$A" ] && [ ! -e "$H" ] || { echo "$D already holds a test copy; use another folder"; exit 1; }
cp -Rc "$SRC" "$A"; xattr -cr "$A"
codesign -d --entitlements - --xml "$SRC" 2>/dev/null > "$D/ent.plist"
mv "$A/Contents/MacOS/PCSX2" "$A/Contents/MacOS/$N"          # its own name, so nobody closes the wrong emulator
plutil -replace CFBundleExecutable -string "$N" "$A/Contents/Info.plist"
plutil -replace CFBundleIdentifier -string "net.ps2test.$N" "$A/Contents/Info.plist"
codesign --force --deep -s - --entitlements "$D/ent.plist" "$A" 2>/dev/null
mkdir -p "$T" "$D/tmp"
for f in inis bios memcards patches gamesettings; do [ ! -d "$REAL/$f" ] || cp -Rc "$REAL/$f" "$T/"; done
sed -i '' -E -e 's/^EnablePINE = .*/EnablePINE = true/' -e "s/^PINESlot = .*/PINESlot = $P/" -e 's/^OutputMuted = .*/OutputMuted = true/' \
  -e 's/^DumpReplaceableTextures = .*/DumpReplaceableTextures = true/' -e 's/^ConfirmShutdown = .*/ConfirmShutdown = false/' "$T/inis/PCSX2.ini"
grep -E '^(EnablePINE|PINESlot|OutputMuted|DumpReplaceableTextures) ' "$T/inis/PCSX2.ini"
cat > "$D/run.sh" <<R
#!/bin/bash
# run.sh GAME.iso [emulator options]    stop it with: pkill -f "$A/"
G=\$1; shift; cd "$D"
HOME="$H" CFFIXED_USER_HOME="$H" TMPDIR="$D/tmp/" nohup "$A/Contents/MacOS/$N" -batch -fastboot "\$@" -- "\$G" > "$D/log.txt" 2>&1 &
echo "socket: $D/tmp/pcsx2.sock.$P   pictures: $T/sstates"
R
chmod +x "$D/run.sh"; echo "ready: $D/run.sh GAME.iso"
