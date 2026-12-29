import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from desktop.core.config import ProjectConfig
from desktop.core.projects import Project, Branding
from desktop.core.ownership import OwnershipSession
from engines.android.builder import build_android
from engines.android.continuity import SigningRegistry
from engines.android.signing import SigningCredentials, create_keystore, fingerprint, sign_bundle
from engines.android.toolchain import AndroidToolchain, ToolchainError

def fixture():
    config=ProjectConfig(app_name="Synthetic test",website_url="https://example.com/",
                            android_package="com.example.fixture",ios_bundle="com.example.fixture")
    return Project("fixture",1,config,Branding()), OwnershipSession.start(config)

def verified():
    project,proof=fixture()
    with patch("desktop.core.ownership.fetch_challenge",return_value=proof.token.encode()):proof.verify()
    return project,proof

class BuildTests(unittest.TestCase):
    def test_gate_rejects_unverified_before_tool_execution(self):
        project,proof=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);tools=AndroidToolchain(root,root/"gradle",root)
            with self.assertRaisesRegex(ValueError,"Verify"):build_android(project,proof,tools,root/"out")
            self.assertFalse((root/"out").exists())

    def test_missing_components_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);tools=AndroidToolchain(root,root/"gradle",root)
            self.assertIn("Android API 36",tools.missing())
            with self.assertRaises(ToolchainError):tools.validate()

    def test_signing_registry_persists_and_prevents_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"keys.db";registry=SigningRegistry(db)
            registry.claim("com.example.fixture","a"*64)
            self.assertEqual(SigningRegistry(db).get("com.example.fixture"),"a"*64)
            registry.claim("com.example.fixture","a"*64)
            with self.assertRaises(ValueError):registry.claim("com.example.fixture","b"*64)

    def test_password_redacted_and_pkcs12_consistency(self):
        c=SigningCredentials(Path("example.p12"),"fixture","synthetic-secret","synthetic-secret")
        self.assertNotIn("synthetic-secret",repr(c))
        with self.assertRaises(ValueError):SigningCredentials(Path("test.p12"),"key","different","password")

    def test_release_requires_continuity(self):
        project,proof=verified()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);tools=AndroidToolchain(root,root/"gradle",root)
            c=SigningCredentials(root/"test.p12","fixture","synthetic-secret","synthetic-secret")
            with self.assertRaisesRegex(ValueError,"registry"):build_android(project,proof,tools,root/"out",signing=c)

    def test_debug_build_orchestration_mock(self):
        project,proof=verified()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);tools=AndroidToolchain(root,root/"gradle",root)
            def compile_fixture(*args,**kwargs):
                output=kwargs["cwd"]/"app/build/outputs/apk/debug";output.mkdir(parents=True)
                (output/"app-debug.apk").write_bytes(b"mock fixture, not APK")
            with patch.object(AndroidToolchain,"validate"),patch("engines.android.builder.run_tool",side_effect=compile_fixture),patch("engines.android.builder.verify_apk",return_value="a"*64),patch("engines.android.builder.verify_apk_identity"):
                report=build_android(project,proof,tools,root/"out")
            self.assertEqual(report["files"]["app-debug.apk"],hashlib.sha256(b"mock fixture, not APK").hexdigest())
            self.assertFalse(report["store_approval"])
            self.assertEqual(json.loads((root/"out/build-report.json").read_text()),report)
            with self.assertRaises(FileExistsError):build_android(project,proof,tools,root/"out")

    def test_failure_never_publishes(self):
        project,proof=verified()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);tools=AndroidToolchain(root,root/"gradle",root)
            with patch.object(AndroidToolchain,"validate"),patch("engines.android.builder.run_tool",side_effect=ToolchainError("failed")):
                with self.assertRaises(ToolchainError):build_android(project,proof,tools,root/"out")
            self.assertFalse((root/"out").exists())

    @unittest.skipUnless(shutil.which("keytool") and shutil.which("java"),"keytool required")
    def test_real_keystore_creation_and_inspection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            jdk=Path(os.environ.get("JAVA_HOME") or Path(shutil.which("java")).resolve().parent.parent)
            tools=AndroidToolchain(jdk,root/"gradle",root)
            password="synthetic-fixture-password"
            creds=SigningCredentials(root/"key.p12","fixture",password,password)
            fp=create_keystore(tools,creds)
            self.assertEqual(fingerprint(tools,creds),fp)
            self.assertEqual(len(fp),64)

    @unittest.skipUnless(shutil.which("keytool") and shutil.which("java") and shutil.which("jarsigner"),"JDK tools required")
    def test_real_keytool_and_bundle_signing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            jdk=Path(os.environ.get("JAVA_HOME") or Path(shutil.which("java")).resolve().parent.parent)
            tools=AndroidToolchain(jdk,root/"gradle",root)
            password="fixture-password-not-for-production"
            c=SigningCredentials(root/"key.p12","fixture",password,password)
            fp=create_keystore(tools,c)
            self.assertEqual(fp,fingerprint(tools,c))
            self.assertEqual(len(fp),64)
            with self.assertRaises(FileExistsError):create_keystore(tools,c)
            unsigned=root/"unsigned.jar";signed=root/"signed.jar"
            with zipfile.ZipFile(unsigned,"w") as jar:jar.writestr("base/example.txt","synthetic payload")
            sign_bundle(tools,c,unsigned,signed,fp)
            self.assertTrue(signed.is_file())
            with self.assertRaises(ToolchainError):sign_bundle(tools,c,unsigned,root/"wrong.jar","a"*64)
