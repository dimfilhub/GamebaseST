"""Build atarist.sqlite3 from the GameBase ST Access database found in the source zips."""
import hashlib
import logging
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path

from access_parser import AccessParser
from access_parser import access_parser as _access

from repository import GameRepository

MDB_NAME = "atari st.mdb"  # compared casefolded, in any folder of any source zip
TESTED_VERSION = "Atari ST(Update#2).zip, database dated 29 October 2022"  # shown to the user
# SHA-256 of the .mdb releases checked value by value with tools/verify_mdb.py;
# when adding one, update TESTED_VERSION above and the README
TESTED = {"0899cc3c58933354398918a40df6d82cf4015e30ad6ef03889d189374d3c4020"}
TABLES = ("Games", "Years", "Publishers", "Developers", "Genres", "PGenres", "Programmers",
          "Artists", "Musicians", "Languages", "Licenses", "Crackers", "Extras")

# the library reports internal Access tables we never read; real failures are checked below
for _name in ("access_parser", "access_parser.utils"):
    logging.getLogger(_name).setLevel(logging.CRITICAL)


class DatabaseError(Exception):
    pass


def jumped_offsets(offsets, end, jumps):
    """Jet3 stores field offsets in one byte; each jump entry <= k puts offset k 256 bytes further."""
    full = [o + 0x100 * sum(j <= k for j in jumps) for k, o in enumerate([*offsets, end])]
    return full[:-1], full[-1]


# access-parser 0.0.6 (pinned) silently drops fields of records longer than 256 bytes without this
_parse_fields = _access.AccessTable._parse_dynamic_length_data


def _parse_fields_fixed(self, record, meta, column_map, null_table):
    if self.version == 3:
        meta.variable_length_field_offsets, meta.var_len_count = jumped_offsets(
            meta.variable_length_field_offsets, meta.var_len_count,
            list(meta.variable_length_jump_table))
        meta.variable_length_jump_table = []
    return _parse_fields(self, record, meta, column_map, null_table)


_access.AccessTable._parse_dynamic_length_data = _parse_fields_fixed


def find_mdb(sources, skip=()):
    """(zip path, member name) of the newest database in the zips of `sources`, or None.
    `skip` names the file zips, which are large and never hold it."""
    found = []
    for path in Path(sources).glob("*.zip"):
        if path.name in skip:
            continue
        try:
            with zipfile.ZipFile(path) as z:
                found += [(i.date_time, path, i.filename) for i in z.infolist()
                          if i.filename.rsplit("/", 1)[-1].casefold() == MDB_NAME]
        except (OSError, zipfile.BadZipFile):
            continue
    return max(found)[1:] if found else None


def read_tables(mdb_path):
    """{table: (columns, rows)} for the tables the app uses."""
    parser = AccessParser(str(mdb_path))
    tables = {}
    for name in TABLES:
        data = parser.parse_table(name)
        if not data or len({len(v) for v in data.values()}) != 1:
            raise DatabaseError(f"table {name} is missing, empty or damaged")
        rows = list(zip(*data.values()))
        if any(isinstance(v, bytes) and v for row in rows for v in row):
            raise DatabaseError(f"table {name} has values that could not be read")
        tables[name] = (list(data), [["" if v == b"" else v for v in row] for row in rows])
    return tables


def _write(tables, db_path, sha):
    with closing(sqlite3.connect(db_path)) as db, db:
        for name, (columns, rows) in tables.items():
            db.execute(f'CREATE TABLE "{name}" ({", ".join(f"[{c}]" for c in columns)})')
            db.executemany(f'INSERT INTO "{name}" VALUES ({",".join("?" * len(columns))})', rows)
        db.execute("CREATE INDEX Games_Id ON Games (GA_Id)")
        db.execute("CREATE INDEX Extras_Game ON Extras (GA_Id)")
        db.execute("CREATE TABLE Source (sha256)")
        db.execute("INSERT INTO Source VALUES (?)", (sha,))


def _check(db_path):
    """Run every query the app uses, so a renamed table or column is rejected here."""
    with closing(GameRepository(db_path)) as repo:
        games = repo.list_games()
        if not games:
            raise DatabaseError("it holds no games")
        first = games[0].id
        repo.details(first), repo.extras(first), repo.front_boxscan_path(first)
        repo.file_to_run(first), next(repo.referenced_paths())


def installed_sha(db_path):
    """Checksum of the .mdb a database was built from; None if unknown."""
    if not Path(db_path).is_file():
        return None
    try:
        with closing(sqlite3.connect(db_path)) as db:
            return db.execute("SELECT sha256 FROM Source").fetchone()[0]
    except (sqlite3.Error, TypeError):
        return None


def update_database(repo, zip_path, member):
    """Convert the database in `zip_path` and make `repo` use it.
    Returns (changed, tested). On any failure the current database is left as it is."""
    try:
        with zipfile.ZipFile(zip_path) as z:
            content = z.read(member)
        sha = hashlib.sha256(content).hexdigest()
        if sha == installed_sha(repo.db_path):
            return False, sha in TESTED
        # same folder as the database, so that installing it is one atomic rename
        with tempfile.TemporaryDirectory(dir=repo.db_path.parent) as tmp:
            mdb, new = Path(tmp) / "source.mdb", Path(tmp) / "new.sqlite3"
            mdb.write_bytes(content)
            _write(read_tables(mdb), new, sha)
            _check(new)
            repo.install(new)
    except DatabaseError:
        raise
    except Exception as e:  # a damaged or unexpected file must not take the app down
        raise DatabaseError(str(e) or type(e).__name__) from e
    return True, sha in TESTED
