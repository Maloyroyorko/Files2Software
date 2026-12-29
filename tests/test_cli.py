import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class CliTests(unittest.TestCase):
    def run_config(self, content: bytes):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "project.json"
            path.write_bytes(content)
            return subprocess.run([sys.executable, str(ROOT / "main.py"), str(path)],
                                  capture_output=True, text=True, check=False)

    def test_valid_command_reports_no_ownership(self):
        result = self.run_config((ROOT / "example-project.json").read_bytes())
        self.assertEqual(result.returncode, 0)
        response = json.loads(result.stdout)
        self.assertFalse(response["ownership_verified"])
        self.assertFalse(response["build_ready"])

    def test_oversized_rejected(self):
        result = self.run_config(b" " * 65537)
        self.assertEqual(result.returncode, 2)

    def test_malformed_rejected(self):
        result = self.run_config(b"{not json")
        self.assertEqual(result.returncode, 2)

    def test_unknown_secret_not_echoed(self):
        project = json.loads((ROOT / "example-project.json").read_bytes())
        project["password"] = "EXAMPLE_PRIVATE_VALUE"
        result = self.run_config(json.dumps(project).encode())
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("EXAMPLE_PRIVATE_VALUE", result.stdout + result.stderr)
