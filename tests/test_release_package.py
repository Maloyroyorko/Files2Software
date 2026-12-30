import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from windows_packaging.verify_release import verify_release
from windows_packaging.prepare_release import native_inventory
from types import SimpleNamespace
from importlib.metadata import PackagePath
import base64

def metadata(content):
    return {"sha256":hashlib.sha256(content).hexdigest(),"bytes":len(content)}

class ReleasePackageTests(unittest.TestCase):
    def fixture(self, root):
        files={"Web2Native.exe":b"test program","LICENSE":b"project license",
               "licenses/THIRD-PARTY.md":b"notice",
               "licenses/build-environment-components.json":b"[]",
               "licenses/license-review.json":b'{"owner_review_required":true}'}
        archive=root/"Portable.zip"
        with zipfile.ZipFile(archive,"w") as z:
            for name,data in files.items():
                z.writestr("Web2Native/"+name,data)
            z.writestr("Web2Native/licenses/bundle-files.json",json.dumps({name:metadata(data) for name,data in files.items()}))
        (root/"Setup.exe").write_bytes(b"synthetic installer")
        items={name:metadata((root/name).read_bytes()) for name in ("Portable.zip","Setup.exe")}
        (root/"SHA256SUMS.txt").write_text("".join(f"{v['sha256']}  {k}\n" for k,v in items.items()))
        (root/"release-manifest.json").write_text(json.dumps({"status":"release-candidate","official_store_approval":False,"physical_device_acceptance":False,"files":items}))
    def test_native_inventory_matches_bytes_and_flags_unresolved(self):
        digest=metadata(b"fixture")
        record=PackagePath("fixture.dll")
        record.hash=SimpleNamespace(mode="sha256",value=base64.urlsafe_b64encode(bytes.fromhex(digest["sha256"])).decode().rstrip("="))
        dist=SimpleNamespace(metadata={"Name":"fixture"},version="1",files=[record])
        inv=native_inventory({"a.dll":digest,"b.exe":metadata(b"other"),"note.txt":digest},[dist])
        self.assertEqual(inv["files"]["a.dll"]["wheel_record_matches"][0]["distribution"],"fixture")
        self.assertEqual(inv["files"]["b.exe"]["status"],"unresolved_origin")
        self.assertNotIn("note.txt",inv["files"])
        self.assertTrue(inv["owner_review_required"])
    def test_candidate_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            self.assertTrue(verify_release(root)["verified"])
    def test_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/"Setup.exe").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                verify_release(root)
    def test_wrong_internal_index_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            archive=root/"Portable.zip"
            with zipfile.ZipFile(archive,"a") as z:
                z.writestr("Web2Native/unindexed.bin",b"unexpected")
            report=json.loads((root/"release-manifest.json").read_text())
            report["files"]["Portable.zip"]=metadata(archive.read_bytes())
            (root/"release-manifest.json").write_text(json.dumps(report))
            (root/"SHA256SUMS.txt").write_text("".join(f"{v['sha256']}  {k}\n" for k,v in report["files"].items()))
            with self.assertRaises(ValueError):
                verify_release(root)
    def test_rc9_requires_web_installer_in_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            report=json.loads((root/"release-manifest.json").read_text())
            report["version"]="1.0.0-rc.9"
            (root/"release-manifest.json").write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,"web setup"):
                verify_release(root)
    def test_stable_claim_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            report=json.loads((root/"release-manifest.json").read_text())
            report["physical_device_acceptance"]=True
            (root/"release-manifest.json").write_text(json.dumps(report))
            with self.assertRaises(ValueError):
                verify_release(root)
