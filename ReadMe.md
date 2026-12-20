# termux-setup

Rebuild kit for Termux on Android after a reset.

## Layout
- `~/Dev/` – all git repos
- `~/t/` – drop zone for `grab` (outside every repo)
- `bin/` – scripts, on PATH via `~/.bashrc`

## Rebuild order
1. `pkg install git openssh termux-api`, new SSH key, add to GitHub (account level)
2. Clone this repo into `~/Dev`
3. `pkg install postgresql`, `initdb`, `createdb cms`
4. Add `bin/` to PATH in `~/.bashrc`

## Scripts
| Script | Usage | Does |
|---|---|---|
| `grab` | `grab`, `grab 3`, `grab '*.sql'` | Copies newest/matching files from Downloads to `~/t` |
| `dedup` | `dedup`, `dedup -y`, `dedup ~/t` | Keeps newest of name / name (n), clean name; dry run unless -y |
| `despace` | `despace`, `despace -r -y`, `despace ~/t/cms2013 -r a different folder` | Keeps newest of name / name (n), clean name; dry run u>
| `gam` | `gam X.patch [Y.patch ...]` | Applies patches one commit each (author reset), all or nothing; refuses if dirty, mid-am or behind/diverged; never pushes |
