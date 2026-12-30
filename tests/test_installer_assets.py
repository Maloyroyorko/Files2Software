import hashlib
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from windows_packaging.installer_assets import create_icon, payload_info, write_payload_include

class InstallerAssetTests(unittest.TestCase):
    def test_icon_contains_standard_sizes(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            create_icon(target)
            with Image.open(target/"Web2Native.ico") as icon:
                self.assertTrue({(16,16),(32,32),(48,48),(64,64),(256,256)}.issubset(icon.ico.sizes()))

    def test_exact_version_and_digest_pinned(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            setup=root/"Web2Native-Studio-1.0.0-rc.9-Setup-x64.exe"
            setup.write_bytes(b"synthetic fixture")
            info=write_payload_include("1.0.0-rc.9", setup, root)
            self.assertEqual(info["sha256"],hashlib.sha256(b"synthetic fixture").hexdigest())
            self.assertEqual(info["url"],"https://github.com/Maloyroyorko/Files2Software/releases/download/v1.0.0-rc.9/"+setup.name)
            self.assertIn(info["sha256"],(root/"payload.iss").read_text())
            setup.write_bytes(b"changed")
            self.assertNotEqual(payload_info("1.0.0-rc.9", setup)["sha256"],info["sha256"])
            with self.assertRaises(ValueError):
                payload_info('1.0.0/other',setup)
            with self.assertRaises(ValueError):
                payload_info('1.0.0-rc.8',setup)
            setup.write_bytes(b"")
            with self.assertRaises(ValueError):
                payload_info("1.0.0-rc.9",setup)
