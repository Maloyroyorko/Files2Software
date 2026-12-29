"""Persist public fingerprint bindings only; never persist signing passwords or key files."""
from contextlib import closing
from pathlib import Path
import re
import sqlite3

class SigningRegistry:
    def __init__(self, path: Path):
        self.path=path
        path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(path,timeout=5)) as db,db:
            db.execute("CREATE TABLE IF NOT EXISTS signing_identities (package TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)")

    def get(self, package):
        with closing(sqlite3.connect(self.path,timeout=5)) as db:
            row=db.execute("SELECT fingerprint FROM signing_identities WHERE package=?",(package,)).fetchone()
            return row[0] if row else None

    def claim(self, package, fingerprint):
        if not re.fullmatch(r"[0-9a-f]{64}",fingerprint):
            raise ValueError("Invalid certificate fingerprint")
        with closing(sqlite3.connect(self.path,timeout=5)) as db,db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT OR IGNORE INTO signing_identities VALUES (?,?)",(package,fingerprint))
            found=db.execute("SELECT fingerprint FROM signing_identities WHERE package=?",(package,)).fetchone()[0]
            if found!=fingerprint:
                raise ValueError("Signing identity differs from the recorded package certificate. Use the original key.")
