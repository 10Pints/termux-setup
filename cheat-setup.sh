#!/bin/bash
# Adds the command "cheat", which shows cheat.txt from this repo.
# Safe to run again at any time: it never changes cheat.txt.
# Run it in Termux:  bash ~/dev/termux-setup/cheat-setup.sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
[ -f "$HERE/cheat.txt" ] || { echo "CHEAT: FAIL: no cheat.txt next to this script ($HERE)"; exit 1; }
if [ -e ~/cheat.txt ] && [ ! -L ~/cheat.txt ]; then
  mv ~/cheat.txt ~/cheat.txt.old; echo "the sheet that was in your home folder is now ~/cheat.txt.old"
fi
ln -sfn "$HERE/cheat.txt" ~/cheat.txt
touch ~/.bashrc
if ! grep -q '^cheat()' ~/.bashrc; then
  cat >> ~/.bashrc <<'E'

# cheat = the whole sheet; cheat git = lines with "git"; cheat add ... = add a line
cheat() {
  if [ "$1" = add ]; then shift; echo "$*" >> ~/cheat.txt; echo "added"
  elif [ $# -gt 0 ]; then grep -i -- "$*" ~/cheat.txt || echo "nothing about: $*"
  else cat ~/cheat.txt; fi
}
E
fi
echo "CHEAT: PASS: $(wc -l < "$HERE/cheat.txt") lines. Now type:  source ~/.bashrc"
