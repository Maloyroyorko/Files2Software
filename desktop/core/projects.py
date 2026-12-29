"""Local project persistence; verification state and credentials are never imported."""
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import uuid
from pydantic import BaseModel, ConfigDict, Field, field_validator
from desktop.core.config import ProjectConfig

class Branding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    accent: str = Field(default="#222222", pattern=r"^#[0-9A-Fa-f]{6}$")
    splash: str = Field(default="Welcome", max_length=80)
    dark: bool = False

    @field_validator("splash")
    @classmethod
    def splash_text(cls, value):
        if value and not value.isprintable():
            raise ValueError("Splash text must be printable")
        return value

@dataclass(frozen=True)
class Project:
    id: str
    revision: int
    config: ProjectConfig
    branding: Branding
    icon: bytes | None = None

class ConflictError(ValueError):
    pass

class ProjectStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        from contextlib import closing
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY, revision INTEGER NOT NULL, config TEXT NOT NULL,
                branding TEXT NOT NULL, icon BLOB)""")

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    @staticmethod
    def decode(row):
        return Project(row[0], row[1], ProjectConfig.model_validate_json(row[2]),
                       Branding.model_validate_json(row[3]), row[4])

    def all(self):
        from contextlib import closing
        with closing(self.connect()) as db:
            return [self.decode(row) for row in db.execute(
                "SELECT id, revision, config, branding, icon FROM projects ORDER BY rowid DESC")]

    def get(self, project_id):
        from contextlib import closing
        with closing(self.connect()) as db:
            row = db.execute("SELECT id, revision, config, branding, icon FROM projects WHERE id=?", (project_id,)).fetchone()
            if row is None:
                raise KeyError("Project not found")
            return self.decode(row)

    def save(self, config, branding, icon=None, previous=None):
        from contextlib import closing
        if icon is not None:
            from desktop.core.assets import normalize_icon
            icon = normalize_icon(icon)
        with closing(self.connect()) as db, db:
            if previous is None:
                project_id = str(uuid.uuid4())
                db.execute("INSERT INTO projects VALUES (?,1,?,?,?)", (project_id, config.model_dump_json(), branding.model_dump_json(), icon))
                revision = 1
            else:
                project_id = previous.id
                if config.build_number < previous.config.build_number:
                    raise ConflictError("Build number cannot decrease")
                cursor = db.execute("UPDATE projects SET revision=revision+1, config=?, branding=?, icon=? WHERE id=? AND revision=?",
                    (config.model_dump_json(), branding.model_dump_json(), icon, project_id, previous.revision))
                if cursor.rowcount != 1:
                    raise ConflictError("Project changed; reopen it before saving")
                revision = previous.revision + 1
        return Project(project_id, revision, config, branding, icon)

    def delete(self, previous):
        from contextlib import closing
        with closing(self.connect()) as db, db:
            if db.execute("DELETE FROM projects WHERE id=? AND revision=?", (previous.id, previous.revision)).rowcount != 1:
                raise ConflictError("Project changed; reopen it before deleting")
