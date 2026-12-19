
### grab
`grab` / `grab N` / `grab 'glob'` copy newest downloads to ~/t (Download + subfolders,
Termux share inbox ~/downloads; zips unpacked). `grab -l` lists candidates,
`grab -f 30` shows anything changed in shared storage in the last 30 min.
Tip: `find` on ~/storage/shared needs a trailing slash (it's a symlink).
