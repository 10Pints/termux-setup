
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
