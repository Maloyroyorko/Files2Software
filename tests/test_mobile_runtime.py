import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tests.mobile_runtime import retry, android_smoke, ios_smoke

class MobileRuntimeTests(unittest.TestCase):
    def test_retry_checks_actual_operation(self):
        with patch("tests.mobile_runtime.time.sleep"), patch("tests.mobile_runtime.run", side_effect=[subprocess.TimeoutExpired("fixture", 1), "ready"]) as action:
            self.assertEqual(retry(action, attempts=2, delay=1, description="failed"), "ready")
            self.assertEqual(action.call_count, 2)

    def test_retry_failure_cannot_pass(self):
        with patch("tests.mobile_runtime.time.sleep"), patch("tests.mobile_runtime.run", side_effect=RuntimeError("not ready")) as action:
            with self.assertRaisesRegex(RuntimeError, "fixture failed"):
                retry(action, attempts=3, delay=1, description="fixture failed")
            self.assertEqual(action.call_count, 3)

    def test_android_rejects_non_fixture(self):
        with patch.dict(os.environ, {"GITHUB_ACTIONS":"true", "W2N_CI_EMULATOR":"1"}):
            with self.assertRaisesRegex(RuntimeError, "synthetic fixture"):
                android_smoke(Path("unused.apk"), Path("unused-sdk"), "com.example.other")

    def test_ios_rejects_non_fixture(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"GITHUB_ACTIONS":"true", "W2N_CI_SIMULATOR":"1"}):
            app = Path(tmp)
            (app/"Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":"com.example.other"}))
            with self.assertRaisesRegex(RuntimeError, "synthetic fixture"):
                ios_smoke(app)

    def test_runtime_requires_ci_opt_in(self):
        with patch.dict(os.environ, {"GITHUB_ACTIONS":"false", "W2N_CI_SIMULATOR":"1", "W2N_CI_EMULATOR":"1"}):
            with self.assertRaisesRegex(RuntimeError, "CI emulator"):
                android_smoke(Path("unused.apk"), Path("unused-sdk"), "com.example.fixture")
            with self.assertRaisesRegex(RuntimeError, "CI simulator"):
                ios_smoke(Path("unused.app"))
