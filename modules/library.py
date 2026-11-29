"""Local SQLite store for cases and image fingerprints. Image files are not stored."""
import hashlib
import io
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageOps

DB_PATH = Path("data") / "proofpixel.db"
LIMITATION = (
    "Only file names and fingerprints are stored on this computer, not the images. "
    "A visual match is an indicator, not proof that two files are related."
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    dhash TEXT NOT NULL,
    added_at TEXT NOT NULL,
    UNIQUE (case_id, sha256)
);
"""


def _connect(db_path):
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _query(db_path, sql, args=()):
    with closing(_connect(db_path)) as con:
        return [dict(row) for row in con.execute(sql, args)]


def _change(db_path, sql, args):
    with closing(_connect(db_path)) as con, con:
        return con.execute(sql, args).lastrowid


def fingerprints(data):
    """Return (sha256, 64-bit difference hash as hex)."""
    with Image.open(io.BytesIO(data)) as img:
        small = ImageOps.exif_transpose(img).convert("L").resize((9, 8))
        pixels = small.tobytes()
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (pixels[row * 9 + col] > pixels[row * 9 + col + 1])
    return hashlib.sha256(data).hexdigest(), f"{bits:016x}"


def create_case(name, notes="", db_path=None):
    name = name.strip()
    if not name:
        raise ValueError("Case name is required.")
    try:
        return _change(db_path, "INSERT INTO cases (name, notes, created_at) VALUES (?, ?, ?)",
                       (name, notes.strip(), _now()))
    except sqlite3.IntegrityError:
        raise ValueError("A case with this name already exists.") from None


def list_cases(db_path=None):
    return _query(db_path, "SELECT * FROM cases ORDER BY id DESC")


def delete_case(case_id, db_path=None):
    _change(db_path, "DELETE FROM cases WHERE id = ?", (case_id,))


def add_item(case_id, filename, data, db_path=None):
    """Add a fingerprint to a case. Returns False if the same file is already in it."""
    sha, dhash = fingerprints(data)
    if _query(db_path, "SELECT 1 FROM items WHERE case_id = ? AND sha256 = ?", (case_id, sha)):
        return False
    _change(db_path, "INSERT INTO items (case_id, filename, sha256, dhash, added_at) "
                     "VALUES (?, ?, ?, ?, ?)", (case_id, filename, sha, dhash, _now()))
    return True


def list_items(case_id, db_path=None):
    return _query(db_path, "SELECT * FROM items WHERE case_id = ? ORDER BY id", (case_id,))


def find_matches(data, max_distance=8, db_path=None):
    """Return saved items that are the same file or look similar, closest first."""
    sha, dhash = fingerprints(data)
    rows = _query(db_path, "SELECT items.*, cases.name AS case_name FROM items "
                           "JOIN cases ON cases.id = items.case_id")
    matches = []
    for row in rows:
        distance = bin(int(dhash, 16) ^ int(row["dhash"], 16)).count("1")
        exact = row["sha256"] == sha
        if exact or distance <= max_distance:
            matches.append({"case": row["case_name"], "filename": row["filename"],
                            "match": "same file" if exact else "looks similar",
                            "distance": distance})
    return sorted(matches, key=lambda m: (m["match"] != "same file", m["distance"]))
