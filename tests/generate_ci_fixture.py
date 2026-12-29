"""Synthetic test fixture for compile-only CI; no HTTP requests or distribution."""
from pathlib import Path
import sys
from unittest.mock import patch
from desktop.core.config import ProjectConfig
from desktop.core.projects import Project, Branding
from desktop.core.ownership import OwnershipSession
from engines.android.exporter import export_android

def main():
    config = ProjectConfig(app_name="CI Fixture", website_url="https://example.com/",
        android_package="com.example.fixture", ios_bundle="com.example.fixture")
    project = Project("fixture", 1, config, Branding())
    session = OwnershipSession.start(config)
    with patch("desktop.core.ownership.fetch_challenge", return_value=session.token.encode()):
        session.verify()
    export_android(project, session, Path(sys.argv[1]))

if __name__ == "__main__":
    main()
