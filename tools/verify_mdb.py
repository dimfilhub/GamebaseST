"""Maintainer check for a new database release: compare our conversion with mdbtools.

Usage: python3 tools/verify_mdb.py <file.mdb>      (needs mdbtools: brew install mdbtools)
If everything matches, add the printed checksum to TESTED in mdb_database.py.
"""
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mdb_database import read_tables  # noqa: E402


def norm(value):
    if value is None or value == "":
        return ""
    if isinstance(value, (bool, float)) and value == int(value):
        value = int(value)
    return str(value).replace("\r\n", "\n")


def main(mdb):
    ok = True
    for name, (columns, rows) in read_tables(mdb).items():
        out = subprocess.run(["mdb-json", mdb, name], capture_output=True, text=True, check=True)
        theirs = [json.loads(line) for line in out.stdout.splitlines()]
        a = Counter(tuple(norm(v) for v in row) for row in rows)
        b = Counter(tuple(norm(r.get(c)) for c in columns) for r in theirs)
        missing_columns = {k for r in theirs for k in r} - set(columns)
        same = a == b and not missing_columns
        ok &= same
        print(f"{name}: {'OK' if same else 'DIFFERENT'} ({len(rows)} rows, mdbtools {len(theirs)})")
    if ok:
        print("All match. SHA-256:", hashlib.sha256(Path(mdb).read_bytes()).hexdigest())
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
