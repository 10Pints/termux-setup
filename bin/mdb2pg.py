#!/usr/bin/env python3
"""mdb2pg.py - read an Access .mdb without Access (pure Python, runs in Termux).

Usage:
  mdb2pg.py in.mdb out.sql schema     copy every user table into a PostgreSQL load
                                      script (one schema, faithful copy)
  mdb2pg.py -q in.mdb [out.txt]       dump the saved queries as SQL (Access dialect),
                                      plus the report and form names (default: stdout)

Needs: pip install access-parser
Table copy: names lower-cased; user.password values are never copied.
Queries: Access stores each saved query in pieces (MSysQueries). -q rebuilds the
SQL and, under each query, prints its raw pieces too, so nothing is lost if the
rebuild is wrong. Hidden "~sq_" queries are the record sources of forms and
reports (~sq_r<report>, ~sq_f<form>), kept because reports are built on them."""
import sys, datetime, decimal
from access_parser import AccessParser

# ---------- saved queries (MSysQueries) ------------------------------------
QTYPE = {1: "SELECT", 2: "MAKE TABLE", 3: "APPEND", 4: "UPDATE", 5: "DELETE",
         6: "CROSSTAB", 7: "DDL", 8: "PASS-THROUGH", 9: "UNION"}
JOIN = {1: "INNER JOIN", 2: "LEFT JOIN", 3: "RIGHT JOIN"}
OBJ_TYPE = {5: "query", -32764: "report", -32768: "form", -32766: "macro", -32761: "module"}

def _v(r, k):
    v = r.get(k)
    return None if v in ("", None) else v

def build_sql(rows):
    """Rebuild one query's SQL from its MSysQueries rows (dicts). Best effort:
    the raw rows are always printed beside it.
    Attribute 1 Flag = query type (1 select, 2 make table, 3 append, 4 update,
    5 delete, 6 crosstab, 9 union); its Name1 = target table. Attribute 3 Flag
    bits: 1 all fields (*), 2 DISTINCT, 8 DISTINCTROW. Attribute 6 = columns
    (Name1 alias, Name2 target field for append/update; crosstab Flag 0 value,
    1 pivot column, 2 row heading)."""
    def key(r):
        o = r.get("Order")
        return (r.get("Attribute") or 0, bytes(o) if isinstance(o, (bytes, bytearray)) else (o or b""))
    rows = sorted(rows, key=key)
    by = {}
    for r in rows:
        by.setdefault(r.get("Attribute"), []).append(r)
    qtype = next((_v(r, "Flag") for r in by.get(1, []) if _v(r, "Flag")), None) \
        or next((_v(r, "Flag") for r in by.get(0, []) if _v(r, "Flag")), None) or 1
    target = next((_v(r, "Name1") for r in by.get(1, []) if _v(r, "Name1")), None)
    flags = next((_v(r, "Flag") or 0 for r in by.get(3, [])), 0) or 0
    kind = QTYPE.get(qtype, f"type {qtype}")
    order = [(_v(r, "Expression") or "") + (" DESC" if (_v(r, "Name1") or "").upper() == "D" else "")
             for r in by.get(11, []) if _v(r, "Expression")]
    tables = [(_v(r, "Name1"), _v(r, "Name2"), _v(r, "Expression")) for r in by.get(5, [])]
    if qtype in (7, 8):                                  # DDL, pass-through: text only
        texts = [_v(r, "Expression") for a in sorted(by) for r in by[a] if _v(r, "Expression")]
        return kind, ("\n".join(texts) + ";") if texts else "-- (no SQL text found: see raw rows)"
    if qtype == 9:                                       # union: the parts are FROM subqueries
        parts = [sub for _, _, sub in tables if sub]
        glue = "\nUNION\n" if flags & 2 else "\nUNION ALL\n"
        sql = glue.join(p.strip() for p in parts)
        if order: sql += "\nORDER BY " + ", ".join(order)
        return kind, sql + ";"
    params = [f"{_v(r,'Name1')}" for r in by.get(2, []) if _v(r, "Name1")]
    colrows = [r for r in by.get(6, []) if _v(r, "Expression") is not None]
    def col(r):
        e, a = _v(r, "Expression"), _v(r, "Name1")
        return f"{e} AS {a}" if a and a != e else e
    # FROM: joins first (chained), then the remaining tables comma-separated
    def tref(name):
        for t, alias, sub in tables:
            if name in (t, alias):
                src = f"({sub})" if sub else f"[{t}]" if t and " " in t else t
                return f"{src} AS {alias}" if alias and alias != t else src
        return name
    used, frm = set(), ""
    for r in by.get(7, []):
        l, rt, on = _v(r, "Name1"), _v(r, "Name2"), _v(r, "Expression")
        j = JOIN.get(_v(r, "Flag"), "JOIN")
        if not frm:
            frm = f"{tref(l)} {j} {tref(rt)} ON {on}"
        else:
            other = rt if l in used else l
            frm = f"({frm}) {j} {tref(other)} ON {on}"
        used.update({l, rt})
    rest = [tref(alias or t) for t, alias, _ in tables if (alias or t) not in used and t not in used]
    frm = ", ".join(([frm] if frm else []) + rest)
    where = [_v(r, "Expression") for r in by.get(8, []) if _v(r, "Expression")]
    group = [_v(r, "Expression") for r in by.get(9, []) if _v(r, "Expression")]
    having = [_v(r, "Expression") for r in by.get(10, []) if _v(r, "Expression")]
    out = []
    if params: out.append("PARAMETERS " + ", ".join(params) + ";")
    dist = " DISTINCTROW" if flags & 8 else " DISTINCT" if flags & 2 else ""
    if qtype == 4:                                       # UPDATE: Name2 = field, Expression = value
        out.append(f"UPDATE {frm}")
        out.append("SET " + ",\n    ".join(f"{_v(r,'Name2') or _v(r,'Name1')} = {_v(r,'Expression')}" for r in colrows))
    elif qtype == 5:                                     # DELETE
        out.append("DELETE " + ", ".join([col(r) for r in colrows] or ["*"]))
        out.append(f"FROM {frm}")
    elif qtype == 6:                                     # CROSSTAB
        val = [col(r) for r in colrows if (_v(r, "Flag") or 0) == 0]
        heads = [col(r) for r in colrows if _v(r, "Flag") == 2]
        pivot = [_v(r, "Expression") for r in colrows if _v(r, "Flag") == 1]
        if val: out.append("TRANSFORM " + ", ".join(val))
        out.append("SELECT " + ",\n       ".join(heads or ["*"]))
        out.append(f"FROM {frm}")
        group = [_v(r, "Expression") for r in by.get(9, []) if _v(r, "Expression") and _v(r, "Flag") != 1]
        if where: out.append("WHERE " + " AND ".join(where))
        if group: out.append("GROUP BY " + ", ".join(group))
        if pivot: out.append("PIVOT " + ", ".join(pivot))
        if order: out.append("ORDER BY " + ", ".join(order))
        return kind, "\n".join(out) + ";"
    else:
        cols = [col(r) for r in colrows]
        if flags & 1: cols.append("*")                   # "output all fields"
        if qtype == 3 and target:                        # APPEND
            fields = [_v(r, "Name2") for r in colrows]
            out.append(f"INSERT INTO {target}" + (f" ({', '.join(fields)})" if all(fields) and fields else ""))
        out.append(f"SELECT{dist} " + ",\n       ".join(cols or ["*"]))
        if qtype == 2 and target: out.append(f"INTO {target}")
        out.append(f"FROM {frm}")
    if where: out.append("WHERE " + " AND ".join(where))
    if group: out.append("GROUP BY " + ", ".join(group))
    if having: out.append("HAVING " + " AND ".join(having))
    if order: out.append("ORDER BY " + ", ".join(order))
    return kind, "\n".join(out) + ";"

def _rows(parsed):
    cols = list(parsed)
    n = len(parsed[cols[0]]) if cols else 0
    return [{c: parsed[c][i] for c in cols} for i in range(n)]

def dump_queries(src, out_path=None):
    db = AccessParser(src)
    objs = _rows(db.get_table("MSysObjects").parse())
    qid = next((o["Id"] for o in objs if o.get("Name") == "MSysQueries"), None)
    if qid is None:
        sys.exit("mdb2pg: no MSysQueries table in this database")
    db.catalog["MSysQueries"] = qid              # access_parser hides system tables
    qrows = _rows(db.get_table("MSysQueries").parse())
    pieces = {}
    for r in qrows:
        pieces.setdefault(r.get("ObjectId"), []).append(r)
    out = open(out_path, "w", encoding="utf-8") if out_path else sys.stdout
    w = out.write
    queries = sorted((o for o in objs if o.get("Type") == 5), key=lambda o: o.get("Name") or "")
    w(f"-- Saved queries in {src.split('/')[-1]}: {len(queries)} (Access SQL, rebuilt by mdb2pg.py -q)\n\n")
    for o in queries:
        rows = pieces.get(o["Id"], [])
        try:
            kind, sql = build_sql(rows)
        except Exception as e:                      # never lose the raw rows
            kind, sql = "?", f"-- rebuild failed: {e}"
        w(f"-- ==== {o['Name']}   [{kind}]\n{sql}\n")
        w("-- raw: attribute | flag | name1 | name2 | expression\n")
        for r in sorted(rows, key=lambda r: r.get("Attribute") or 0):
            w(f"--   {r.get('Attribute')} | {r.get('Flag')} | {r.get('Name1') or ''} | "
              f"{r.get('Name2') or ''} | {' '.join((r.get('Expression') or '').split())}\n")
        w("\n")
    for t, label in ((-32764, "Reports"), (-32768, "Forms")):
        names = sorted(o.get("Name") or "" for o in objs if o.get("Type") == t)
        w(f"-- {label} ({len(names)}): " + ", ".join(names) + "\n")
    if out_path:
        out.close()
        print(len(queries), "queries written to", out_path)

# ---------- table copy -------------------------------------------------------
REDACT = {("user", "password")}           # values never copied
PGTYPE = {1: "boolean", 2: "smallint", 3: "smallint", 4: "integer", 5: "numeric(19,4)",
          6: "real", 7: "double precision", 8: "timestamp", 9: "bytea", 10: "text",
          11: "bytea", 12: "text", 15: "uuid", 16: "numeric"}

def qi(name): return '"' + name.lower().replace('"', '""') + '"'

def cell(v):
    if v is None or (isinstance(v, str) and v == "(Empty Date)"): return r"\N"
    if isinstance(v, bool): return "t" if v else "f"
    if isinstance(v, (bytes, bytearray)): return "\\\\x" + bytes(v).hex()
    if isinstance(v, datetime.datetime): return v.isoformat(sep=" ")
    s = str(v)
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")

def copy_tables(src, out_path, schema):
    db = AccessParser(src)
    names = sorted(n for n in db.catalog if not n.lower().startswith("msys"))
    out = open(out_path, "w", encoding="utf-8")
    w = out.write
    w(f"-- Faithful copy of {src.split('/')[-1]} into schema {schema}.\n")
    w("-- Generated by mdb2pg.py. Names lower-cased; values of user.password NOT copied (NULL).\n")
    w("-- Load: psql cms -f this_file.sql   (drops and rebuilds the schema)\n")
    w("\\set ON_ERROR_STOP on\nBEGIN;\nSET LOCAL client_min_messages = warning;\n")
    w(f"DROP SCHEMA IF EXISTS {schema} CASCADE;\nCREATE SCHEMA {schema};\nSET LOCAL search_path = {schema};\n\n")
    summary, pk_sql = [], []
    for n in names:
        tbl = db.get_table(n)
        cols = sorted(tbl.columns.values(), key=lambda c: c.column_id if hasattr(c, "column_id") else 0)
        cols = list(tbl.columns.values())
        data = tbl.parse()
        tname = n.lower()
        defs = []
        for c in cols:
            typ = PGTYPE.get(c.type, "text")
            defs.append(f"  {qi(c.col_name_str)} {typ}")
        w(f"CREATE TABLE {qi(n)} (\n" + ",\n".join(defs) + "\n);\n")
        colnames = [c.col_name_str for c in cols]
        nrows = len(data[colnames[0]]) if colnames and colnames[0] in data else 0
        if nrows:
            w(f"COPY {qi(n)} (" + ", ".join(qi(c) for c in colnames) + ") FROM stdin;\n")
            for i in range(nrows):
                vals = []
                for c in colnames:
                    v = data[c][i] if c in data else None
                    if (tname, c.lower()) in REDACT: v = None
                    vals.append(cell(v))
                w("\t".join(vals) + "\n")
            w("\\.\n")
        w("\n")
        # primary key: use declared key if present and data is unique and non-null
        pk = None
        try:
            pk = [c for c in (tbl.primary_keys or [])]
        except Exception:
            pk = None
        idcol = next((c for c in colnames if c.lower() == "id"), None)
        keycols = pk if pk else ([idcol] if idcol else [])
        keycols = [k if isinstance(k, str) else getattr(k, "col_name_str", str(k)) for k in keycols]
        if keycols and all(k in data for k in keycols) and nrows:
            tuples = list(zip(*[data[k] for k in keycols]))
            if all(None not in t for t in tuples) and len(set(tuples)) == len(tuples):
                pk_sql.append(f"ALTER TABLE {qi(n)} ADD PRIMARY KEY (" + ", ".join(qi(k) for k in keycols) + ");")
        summary.append((n, nrows))
    w("-- Primary keys (declared key, else unique non-null id column)\n" + "\n".join(pk_sql) + "\n\nCOMMIT;\n")
    out.close()
    print(len(summary), "tables,", sum(r for _, r in summary), "rows,", len(pk_sql), "primary keys")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] in ("-q", "--queries") and len(a) in (2, 3):
        dump_queries(a[1], a[2] if len(a) == 3 else None)
    elif len(a) == 3 and not a[0].startswith("-"):
        copy_tables(*a)
    else:
        sys.exit(__doc__)
