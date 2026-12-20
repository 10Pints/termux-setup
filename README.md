
### grab
`grab` / `grab N` / `grab 'glob'` copy newest downloads to ~/t (Download + subfolders,
Termux share inbox ~/downloads; zips unpacked). `grab -l` lists candidates,
`grab -f 30` shows anything changed in shared storage in the last 30 min.
Tip: `find` on ~/storage/shared needs a trailing slash (it's a symlink).

### cleandl
Clears the download folders by MOVING everything to a dated archive (nothing deleted):
`~/storage/shared/Download` and the Share->Termux inbox `~/downloads`
-> `~/storage/shared/Archive/downloads-YYYYMMDD-HHMM` (visible in file managers,
outside Download so grab never re-grabs it).
- `cleandl`               dry run, lists what would move
- `cleandl -y`            do it
- `cleandl -y '*.sql'`    only matching entries
Typical cycle: `cleandl -y` -> download the new files -> `grab ...` -> move into repo -> commit.
Release order: check versions -> run tests (failures = 0) -> commit -> push -> THEN tag.
Wrong tag? `git tag -d T && git push origin :refs/tags/T`, then re-tag the right commit.

### gam
Apply patches to the current repo, one commit each, all or nothing:
`gam X.patch [Y.patch ...]` (names as given, else from ~/t). For each patch: `git am`,
then `commit --amend --reset-author` (you become the author). Any failure undoes
everything gam did. Refuses to start mid-am/rebase/merge, with uncommitted changes, or
when the branch is behind or has diverged from its upstream (fetches first). Shows the
log at the end; never pushes.
Cycle: `grab -m X.patch` -> `cd` into the repo -> `gam X.patch` -> check log -> `git push`.
