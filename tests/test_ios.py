import json
import plistlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from PIL import Image
from desktop.core.config import ProjectConfig
from desktop.core.projects import Branding,Project
from desktop.core.ownership import OwnershipSession
from engines.ios.exporter import export_ios,read_handoff,validate_ios
from engines.ios.builder import IOSSigning,export_options,build_ios,IOSBuildError,_safe_ipa_entries,_validate_app

def fixture(**kwargs):
    values={"app_name":"iOS Fixture","website_url":"https://example.com/","android_package":"com.example.fixture","ios_bundle":"com.example.fixture"}
    config=ProjectConfig(**(values|kwargs))
    project=Project("fixture",1,config,Branding())
    proof=OwnershipSession.start(config)
    return project,proof

def verified(**kwargs):
    project,proof=fixture(**kwargs)
    with patch("desktop.core.ownership.fetch_challenge",return_value=proof.token.encode()):proof.verify()
    return project,proof

class IOSExportTests(unittest.TestCase):
    def test_unverified_denied(self):
        project,proof=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"source"
            with self.assertRaisesRegex(ValueError,"Verify"):export_ios(project,proof,out)
            self.assertFalse(out.exists())

    def test_export_identity_security_and_icon(self):
        project,proof=verified(app_name='Name & "Company"',build_number=2)
        with tempfile.TemporaryDirectory() as tmp:
            out=export_ios(project,proof,Path(tmp)/"source")
            info=plistlib.loads((out/"App/Info.plist").read_bytes())
            self.assertEqual(info["CFBundleDisplayName"],project.config.app_name)
            self.assertFalse(info["NSAppTransportSecurity"]["NSAllowsArbitraryLoads"])
            self.assertEqual(info["WKAppBoundDomains"],["example.com"])
            self.assertIn("PRODUCT_BUNDLE_IDENTIFIER = com.example.fixture",(out/"Config.xcconfig").read_text())
            self.assertTrue((out/"Web2Native.xcodeproj/project.pbxproj").is_file())
            self.assertTrue((out/"Web2Native.xcodeproj/xcshareddata/xcschemes/Web2Native.xcscheme").is_file())
            with Image.open(out/"App/Assets.xcassets/AppIcon.appiconset/AppIcon.png") as icon:
                self.assertEqual((icon.mode,icon.size),("RGB",(1024,1024)))
            restored=read_handoff(out/"handoff.json")
            self.assertEqual(restored.config,project.config)
            self.assertEqual(restored.branding,project.branding)
            self.assertNotIn(proof.token,(out/"handoff.json").read_text())
            with self.assertRaises(FileExistsError):export_ios(project,proof,out)

    def test_domain_limit(self):
        domains=("example.com",)+tuple("sub"+str(i)+".example.com" for i in range(10))
        project,_=fixture(allowed_domains=domains)
        with self.assertRaisesRegex(ValueError,"ten"):validate_ios(project)

    def test_handoff_does_not_accept_credentials_or_proof(self):
        project,proof=verified()
        with tempfile.TemporaryDirectory() as tmp:
            source=export_ios(project,proof,Path(tmp)/"source")
            path=source/"handoff.json"
            data=json.loads(path.read_text());data["verified"]=True
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):read_handoff(path)

    def test_native_template_controls(self):
        from engines.ios.exporter import TEMPLATE
        source=(TEMPLATE/"App/WebViewController.swift").read_text()
        for token in ("limitsNavigationsToAppBoundDomains = true","javaScriptCanOpenWindowsAutomatically = false",
            "decisionHandler(.cancel)","decisionHandler(.deny)","isInspectable = false"):
            self.assertIn(token,source)
        self.assertNotIn("addScriptMessageHandler(",source)
        self.assertNotIn("loadFileURL(",source)

class IOSBuildTests(unittest.TestCase):
    def test_signing_options(self):
        signing=IOSSigning("ABCDEFGHIJ","manual","Fixture Distribution")
        options=export_options(signing,"com.example.fixture")
        self.assertEqual(options["provisioningProfiles"],{"com.example.fixture":"Fixture Distribution"})
        self.assertEqual(options["method"],"app-store-connect")
        self.assertFalse(options["manageAppVersionAndBuildNumber"])
        self.assertNotIn("provisioningProfiles",export_options(IOSSigning("ABCDEFGHIJ"),"com.example.fixture"))
        for invalid in ("short","abcd123456","ABCDEFGHI!"):
            with self.assertRaises(ValueError):IOSSigning(invalid)

    def test_non_macos_fails_closed(self):
        project,proof=verified()
        with tempfile.TemporaryDirectory() as tmp,patch("engines.ios.builder.sys.platform","win32"):
            out=Path(tmp)/"output"
            with self.assertRaisesRegex(IOSBuildError,"Mac"):build_ios(project,proof,out)
            self.assertFalse(out.exists())

    def test_build_proof_gate_precedes_xcode(self):
        project,proof=fixture()
        with tempfile.TemporaryDirectory() as tmp,patch("engines.ios.builder.check_xcode") as check:
            with self.assertRaises(ValueError):build_ios(project,proof,Path(tmp)/"out")
            check.assert_not_called()

    def test_ipa_validation_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"invalid.ipa"
            with zipfile.ZipFile(path,"w") as archive:archive.writestr("Payload/../evil","bad")
            with self.assertRaises(IOSBuildError):_safe_ipa_entries(path)
            with zipfile.ZipFile(path,"w") as archive:archive.writestr("Payload/Fixture.app/Info.plist","fixture")
            self.assertEqual(_safe_ipa_entries(path),"Fixture.app")

    def test_simulator_build_orchestration(self):
        project,proof=verified()
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"output"
            def invoke(args,stage,**ignored):
                self.assertIn("CODE_SIGNING_ALLOWED=NO",args)
                derived=args[args.index("-derivedDataPath")+1]
                app=derived/"Build/Products/Debug-iphonesimulator/Web2Native.app"
                app.mkdir(parents=True)
                (app/"Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":project.config.ios_bundle,
                    "CFBundleVersion":"1","CFBundleShortVersionString":"1.0.0","CFBundleSupportedPlatforms":["iPhoneSimulator"]}))
                return b"",b""
            with patch("engines.ios.builder.check_xcode",return_value="Xcode 26.0"),patch("engines.ios.builder._invoke",side_effect=invoke):
                report=build_ios(project,proof,out)
            self.assertEqual(report["mode"],"unsigned-simulator")
            self.assertFalse(report["store_approval"])
            self.assertTrue((out/"Web2Native.app/Info.plist").is_file())

    def test_identity_mismatch(self):
        project,_=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            app=Path(tmp)
            (app/"Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":"com.bad.app"}))
            with self.assertRaises(IOSBuildError):_validate_app(app,project,"iPhoneOS")

    def test_distribution_flow_requires_verification_before_publish(self):
        project,proof=verified()
        signing=IOSSigning("ABCDEFGHIJ","manual","CI Profile")
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"output"
            def invoke(args,stage,**ignored):
                if stage=="Signed iOS archive":
                    self.assertIn("DEVELOPMENT_TEAM=ABCDEFGHIJ",args)
                    archive=args[args.index("-archivePath")+1]
                    (archive/"Products/Applications/Web2Native.app").mkdir(parents=True)
                elif stage=="App Store IPA export":
                    options=plistlib.loads(args[args.index("-exportOptionsPlist")+1].read_bytes())
                    self.assertEqual(options["teamID"],"ABCDEFGHIJ")
                    export_dir=args[args.index("-exportPath")+1];export_dir.mkdir()
                    with zipfile.ZipFile(export_dir/"fixture.ipa","w") as zip:
                        zip.writestr("Payload/Web2Native.app/Info.plist","fixture")
                elif stage=="Local IPA extraction":
                    (args[-1]/"Payload/Web2Native.app").mkdir(parents=True)
                return b"",b""
            with patch("engines.ios.builder.check_xcode",return_value="Xcode 26.0"),patch("engines.ios.builder._invoke",side_effect=invoke),patch("engines.ios.builder._validate_app",side_effect=[None,IOSBuildError("certificate mismatch")]):
                with self.assertRaises(IOSBuildError):build_ios(project,proof,out,signing=signing)
            self.assertFalse(out.exists())
            with patch("engines.ios.builder.check_xcode",return_value="Xcode 26.0"),patch("engines.ios.builder._invoke",side_effect=invoke),patch("engines.ios.builder._validate_app") as verify:
                report=build_ios(project,proof,out,signing=signing)
            self.assertEqual(verify.call_count,2)
            self.assertEqual(verify.call_args.kwargs,{"distribution":True})
            self.assertEqual(set(report["files"]),{"Web2Native.xcarchive","app-release.ipa"})
            self.assertFalse(report["store_approval"])
