#!/bin/bash
# Puts Terry's cheat sheet on the phone and adds the command "cheat".
# Run it in Termux (not on the server):  bash ~/storage/shared/Download/cheat-setup.sh
set -e
[ -f ~/cheat.txt ] && cp ~/cheat.txt ~/cheat.txt.old && echo "your old sheet is kept as ~/cheat.txt.old"
cat > ~/cheat.txt <<'E'
== IN AND OUT
ssh cms                  phone -> server
db                       server -> database (terry small)
db john large            another copy
\q                       leave the database
exit                     leave the server

== PSQL
SET search_path = cms, public;   FIRST, every time
\l cms*                  list our databases
\c cms_dev_rob_small     switch database
\dt cms.*                list the tables
\d node                  describe a table
\df api.*                list the API functions
\timing on               show how long things take
\pset pager off          stop the : pager
BEGIN; ... ROLLBACK;     try things, keep nothing
at the : prompt          space=more b=back /word=search q=quit

== INSTALL A PATCH (phone, in ~/dev/CMS-DEV)
git pull --ff-only       get the latest
grab -m X.patch          fetch it from Downloads
gam X.patch              apply it
ship                     push, load the server, test

== GIT
git status -sb           anything not saved?
git log --oneline -5     last five commits
git tag -a v0.41-name    make a tag
git push origin v0.41-name    send the tag

== BASH
Ctrl-C                   stop it
Tab / up arrow           finish the word / last command
Ctrl-R                   search old commands
grep -n "PASS" file      find text in a file
tail -f file             watch a file grow
cmd 2>&1 | tee file      see the output and save it

== SERVER SCRIPTS (type on the phone)
ssh -t cms sudo bash /opt/cms/CMS-DEV/prototype/ops/  then, no space:
set-password.sh eng1             set a demo password
reset-demo.sh                    demo back to 92%
server-setup.sh --dev-status     which copies are behind
server-setup.sh --dev john small remake a copy (WIPES IT)

== MINE
E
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
echo "CHEAT: PASS. Now type:  source ~/.bashrc"
