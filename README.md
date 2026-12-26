# termux-setup

Rebuild kit for Termux on Android after a reset, plus the everyday scripts.

## Layout
- `~/dev/` - all git repos (lowercase)
- `~/t/` - drop zone for `grab` (outside every repo; move files out, don't leave them)
- `bin/` - scripts, on PATH via `~/.bashrc`
- `dotfiles/bashrc` - `~/.bashrc` is a symlink to it (PATH, starts PostgreSQL, PGDATABASE=cms)

## Rebuild order
1. `pkg install git openssh termux-api`, new SSH key, add it to GitHub (account level)
2. `termux-setup-storage` (gives `~/storage/...`, needed by grab and cleandl)
3. Clone this repo into `~/dev`
4. `ln -sf ~/dev/termux-setup/dotfiles/bashrc ~/.bashrc`, then open a new session
5. `pkg install postgresql`, `initdb "$PREFIX/var/lib/postgresql"`, `createdb cms`

## Scripts
| Script | Usage | Does |
|---|---|---|
| `grab` | `grab`, `grab 3`, `grab '*.sql'`, `grab -m X`, `grab -l`, `grab -f 30` | Copies (or with `-m` moves) the newest/matching downloads into `~/t`; unzips zips |
| `gam` | `gam X.patch [Y.patch ...]` | Applies patches one commit each (author reset), all or nothing; refuses if dirty, mid-am or behind/diverged; never pushes |
| `ship` | `ship`, `ship -n` | Pushes (with new annotated tags), runs the repo's server test (`load:` line in its `.ship` file), then checks phone, GitHub and server have the same commit: `ALL MATCH` or what doesn't; refuses if dirty, mid-am, behind or diverged |
| `cleandl` | `cleandl`, `cleandl -y`, `cleandl -y '*.sql'` | Moves everything in the download folders to a dated archive; dry run unless `-y` |
| `dedup` | `dedup`, `dedup -y`, `dedup ~/t` | Keeps the newest of `name` / `name (n)` under the clean name, deletes the rest; dry run unless `-y` |
| `despace` | `despace`, `despace -r -y`, `despace ~/t -r` | Renames files/folders: spaces to `_`, removes quotes; `-r` recursive; never overwrites; dry run unless `-y` |
| `mdb2pg.py` | `mdb2pg.py in.mdb out.sql schema`, `mdb2pg.py -q in.mdb [out.txt]` | Copies an Access .mdb into a PostgreSQL load script (one schema; `user.password` never copied); `-q` dumps the saved queries as SQL plus report/form names. Needs `pip install access-parser` |

Every script prints its help with `-h`.

## Everyday cycles
- **Downloads:** `cleandl -y` -> download the new files -> `grab ...` -> move into the repo -> commit.
- **Patches from Claude:** `grab -m X.patch` -> `cd` into the repo -> `gam X.patch` -> check the log
  -> (tag: `git tag -a T`, write the message) -> `ship`. Read its last line: `ALL MATCH`.
- **Release:** check versions -> run tests (failures = 0) -> commit -> push -> THEN tag
  (`git tag -a T`, write the message, `git push origin T`).
- **Wrong tag?** `git tag -d T && git push origin :refs/tags/T`, then re-tag the right commit.

## Script notes

### grab
`grab` / `grab N` / `grab 'glob'` copy newest downloads to ~/t (Download + subfolders,
Termux share inbox ~/downloads; zips unpacked). `-m` moves instead of copying.
`grab -l` lists candidates, `grab -f 30` shows anything changed in shared storage in
the last 30 min.
Tip: `find` on ~/storage/shared needs a trailing slash (it's a symlink).

### gam
For each patch, in order: `git am`, then `commit --amend --reset-author` (you become
the author). Any failure undoes everything gam did. Refuses to start mid-am/rebase/
merge, with uncommitted changes, or when the branch is behind or has diverged from
its upstream (fetches first). Shows the log at the end; never pushes.

### cleandl
Clears the download folders by MOVING everything to a dated archive (nothing deleted):
`~/storage/shared/Download` and the Share->Termux inbox `~/downloads`
-> `~/storage/shared/Archive/downloads-YYYYMMDD-HHMM` (visible in file managers,
outside Download so grab never re-grabs it). Hidden entries are left alone.

### dedup
For each family `name.ext`, `name (1).ext`, `name (2).ext` ... keeps the newest
(modified time) as `name.ext` and deletes the rest. Default folder: Downloads.

### mdb2pg.py
Made `prototype/db/migration/cms1_migration.sql` in CMS-DEV from `CMS 1.7.2.8.mdb`.
Pure Python (`access_parser`), so it runs in Termux with no mdbtools. Table names are
lower-cased; Access system tables (`MSys*`) are skipped by the table copy. Load the
output with `psql cms -f out.sql` (drops and rebuilds the schema).
`-q` reads the saved queries instead (`MSysObjects` + `MSysQueries`) and rebuilds each
one's SQL in Access dialect, with the query's raw pieces printed under it (so nothing
is lost if the rebuild is wrong), then lists the reports and forms. Hidden `~sq_r...`
/ `~sq_f...` queries are the record sources of reports and forms.

### despace
Spaces become underscores, `'` and `"` are removed, runs of underscores squeezed to
one. Renames deepest items first; if the new name exists, that item is skipped.

Extra keys: `mkdir -p ~/.termux && cp ~/dev/termux-setup/dotfiles/termux.properties ~/.termux/ && termux-reload-settings`
