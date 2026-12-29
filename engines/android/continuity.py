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
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS signing_identities (package TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)")
            columns = {row[1] for row in db.execute("PRAGMA table_info(signing_identities)")}
            if "max_build" not in columns:
                db.execute("ALTER TABLE signing_identities ADD COLUMN max_build INTEGER NOT NULL DEFAULT 0")

    def get(self, package):
        with closing(sqlite3.connect(self.path,timeout=5)) as db:
            row=db.execute("SELECT fingerprint FROM signing_identities WHERE package=?",(package,)).fetchone()
            return row[0] if row else None

    def check(self, package, fingerprint, build=0):
        with closing(sqlite3.connect(self.path,timeout=5)) as db:
            row=db.execute("SELECT fingerprint,max_build FROM signing_identities WHERE package=?",(package,)).fetchone()
        if row and (row[0]!=fingerprint or (build and build<row[1])):
            raise ValueError("Signing identity or build number differs from recorded release history")

    def claim(self, package, fingerprint, build=0):
        if not re.fullmatch(r"[0-9a-f]{64}",fingerprint):
            raise ValueError("Invalid certificate fingerprint")
        with closing(sqlite3.connect(self.path,timeout=5)) as db,db:
            db.execute("BEGIN IMMEDIATE")
            if type(build) is not int or not 0 <= build <= 2_100_000_000:
                raise ValueError("Invalid release build number")
            db.execute("INSERT OR IGNORE INTO signing_identities(package,fingerprint,max_build) VALUES (?,?,?)",(package,fingerprint,build))
            found, previous=db.execute("SELECT fingerprint,max_build FROM signing_identities WHERE package=?",(package,)).fetchone()
            if found!=fingerprint:
                raise ValueError("Signing identity differs from the recorded package certificate. Use the original key.")
            if build and build<previous:
                raise ValueError("Build number cannot decrease below the last signed release")
            db.execute("UPDATE signing_identities SET max_build=max(max_build,?) WHERE package=?",(build,package))
