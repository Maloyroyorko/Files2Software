from dataclasses import replace
from pathlib import Path
import hashlib
import json
import os
import plistlib
import tempfile
import unittest
from unittest.mock import patch

from desktop.core.compliance import assess, project_digest, validate_policy_links
from desktop.core.projects import Branding, MobileFeatures
from desktop.core.release_gate import check_device_evidence, evidence_template, require_build_ready, BuildUnavailable
from engines.android.continuity import SigningRegistry
from engines.android.toolchain import AndroidToolchain, clean_env, build_environment, ToolchainError
from engines.android.exporter import export_android
from engines.ios.exporter import export_ios
from tests.test_android_build import verified

class ReleaseCandidateTests(unittest.TestCase):
    def test_privacy_urls_must_be_verified(self):
        project,proof=verified()
        with self.assertRaises(ValueError):
            validate_policy_links(replace(project,branding=Branding(features=MobileFeatures(privacy_url="https://other.example.com/privacy"))))
        compliant=replace(project,branding=Branding(features=MobileFeatures(privacy_url="https://example.com/privacy",deletion_url="https://example.com/delete")))
        report=assess(compliant,proof)
        self.assertTrue(report["local_checks"]["privacy_policy_link_configured"])
        self.assertTrue(report["local_checks"]["domain_control"])
        self.assertFalse(report["store_submission_ready"])
        self.assertFalse(report["store_approval"])
        self.assertNotEqual(project_digest(compliant),project_digest(project))
        self.assertNotIn(proof.token,json.dumps(report))

    def test_generated_readiness_report_and_privacy_manifest(self):
        project,proof=verified()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            android=export_android(project,proof,root/"android")
            ios=export_ios(project,proof,root/"ios")
            self.assertEqual(json.loads((android/"store-readiness.json").read_text()),json.loads((ios/"store-readiness.json").read_text()))
            plist=plistlib.loads((ios/"App/PrivacyInfo.xcprivacy").read_bytes())
            self.assertFalse(plist["NSPrivacyTracking"])
            self.assertIn("CA92.1",plist["NSPrivacyAccessedAPITypes"][0]["NSPrivacyAccessedAPITypeReasons"])
            self.assertIn("PrivacyInfo.xcprivacy",(ios/"Web2Native.xcodeproj/project.pbxproj").read_text())
            self.assertIn("dataExtractionRules",(android/"app/src/main/AndroidManifest.xml").read_text())
            self.assertIn("device-transfer",(android/"app/src/main/res/xml/data_extraction_rules.xml").read_text())

    def test_env_scrubs_build_overrides(self):
        with patch.dict(os.environ,{"ORG_GRADLE_PROJECT_test":"test","GRADLE_USER_HOME":"fixture",
                                  "JDK_JAVA_OPTIONS":"fixture","W2N_STORE_PASSWORD":"fixture","CLASSPATH":"fixture",
                                  "GITHUB_TOKEN":"fixture","AWS_SECRET_ACCESS_KEY":"fixture"}):
            env=clean_env(Path("jdk"),Path("sdk"))
            for key in ("ORG_GRADLE_PROJECT_test","GRADLE_USER_HOME","JDK_JAVA_OPTIONS","W2N_STORE_PASSWORD","CLASSPATH","GITHUB_TOKEN","AWS_SECRET_ACCESS_KEY"):
                self.assertNotIn(key,env)
        with tempfile.TemporaryDirectory() as tmp,patch("engines.android.toolchain.Path.home",return_value=Path(tmp)):
            tools=AndroidToolchain(Path(tmp),Path(tmp)/"gradle",Path(tmp))
            self.assertEqual(Path(build_environment(tools)["GRADLE_USER_HOME"]),(Path(tmp)/".web2native-gradle").resolve())
            (Path(tmp)/".web2native-gradle/init.gradle").touch()
            with self.assertRaises(ToolchainError):
                build_environment(tools)

    def test_apk_identity_and_target_required(self):
        from engines.android.signing import verify_apk_identity
        project,_=verified()
        tools=AndroidToolchain(Path("jdk"),Path("gradle"),Path("sdk"))
        good=b"package: name='com.example.fixture' versionCode='1' versionName='1.0.0'\ntargetSdkVersion:'36'\n"
        with patch("engines.android.signing.run_tool",return_value=good):
            verify_apk_identity(tools,Path("fixture.apk"),project.config)
        with patch("engines.android.signing.run_tool",return_value=good.replace(b"36",b"35")):
            with self.assertRaises(ToolchainError):
                verify_apk_identity(tools,Path("fixture.apk"),project.config)
        with patch("engines.android.signing.run_tool",return_value=good.replace(b"com.example.fixture",b"com.example.other")):
            with self.assertRaises(ToolchainError):
                verify_apk_identity(tools,Path("fixture.apk"),project.config)

    def test_registry_build_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry=SigningRegistry(Path(tmp)/"registry.db")
            registry.claim("com.example.fixture","a"*64,10)
            with self.assertRaises(ValueError):
                registry.check("com.example.fixture","a"*64,9)
            with self.assertRaises(ValueError):
                registry.claim("com.example.fixture","a"*64,9)
            registry.claim("com.example.fixture","a"*64,11)
            registry.check("com.example.fixture","a"*64,11)

    def test_device_evidence_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/"test.apk";file.write_bytes(b"synthetic")
            evidence=evidence_template()
            with self.assertRaises(ValueError):
                check_device_evidence(evidence,file,"android")
            evidence.update(environment="physical_device",platform="android",device_model="Synthetic fixture",os_version="fixture",
                            tested_at="2026-12-30T09:00:00+06:00",tested_by="unit-test",artifact_sha256=hashlib.sha256(b"synthetic").hexdigest())
            with self.assertRaises(ValueError):
                check_device_evidence(evidence,file,"android")
            evidence["results"]={k:"pass" for k in evidence["results"]}
            evidence["environment"]="simulator"
            with self.assertRaises(ValueError):
                check_device_evidence(evidence,file,"android")
            evidence["environment"]="physical_device"
            evidence["results"]["branding_screens"]="pending"
            with self.assertRaises(ValueError):
                check_device_evidence(evidence,file,"android")
            evidence["results"]["branding_screens"]="pass"
            self.assertFalse(check_device_evidence(evidence,file,"android")["independent_verification"])
            file.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                check_device_evidence(evidence,file,"android")
        with self.assertRaises(BuildUnavailable):
            require_build_ready()
