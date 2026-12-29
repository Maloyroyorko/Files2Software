import json
import plistlib
import tempfile
import unittest
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path
from desktop.core.projects import Branding, MobileFeatures, ProjectStore
from engines.android.exporter import export_android
from engines.ios.exporter import export_ios, read_handoff
from tests.test_android_build import verified

NS = "{http://schemas.android.com/apk/res/android}"

class NativeFeaturesTests(unittest.TestCase):
    def test_defaults_and_partial_firebase_rejected(self):
        self.assertTrue(Branding.model_validate({"accent":"#222222","splash":"Welcome","dark":False}).features.offline)
        with self.assertRaises(ValueError):
            MobileFeatures(firebase_app_id="1:123:android:abc")
        with self.assertRaises(ValueError):
            MobileFeatures(firebase_app_id="1:123:android:abc", firebase_sender="456", firebase_project="fixture-project", firebase_api_key="public")

    def test_optional_capability_exports_and_storage(self):
        project, proof = verified()
        features = MobileFeatures(deep_links=True, files=True, ios_push=True, firebase_app_id="1:123:android:abc",
                                  firebase_sender="123", firebase_project="fixture-project", firebase_api_key="synthetic-public")
        project = replace(project, branding=Branding(features=features))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = ProjectStore(root/"projects.db")
            saved = db.save(project.config, project.branding)
            self.assertEqual(db.get(saved.id).branding.features, features)
            android = export_android(project, proof, root/"android")
            manifest = ET.parse(android/"app/src/main/AndroidManifest.xml")
            permissions = {x.get(NS+"name") for x in manifest.findall("uses-permission")}
            self.assertEqual(permissions, {"android.permission.INTERNET","android.permission.POST_NOTIFICATIONS"})
            data = manifest.find(".//intent-filter/data")
            self.assertEqual(data.get(NS+"host"), "example.com")
            self.assertEqual(data.get(NS+"scheme"), "https")
            self.assertEqual(manifest.find(".//service").get(NS+"exported"), "false")
            self.assertIn("firebase-messaging", (android/"app/build.gradle.kts").read_text())
            self.assertIn("android.useAndroidX=true", (android/"gradle.properties").read_text())
            self.assertEqual(json.loads((android/"app/src/main/assets/project.json").read_text())["features"], features.model_dump())
            ios = export_ios(project, proof, root/"ios")
            ent = plistlib.loads((ios/"App/Capabilities.entitlements").read_bytes())
            self.assertEqual(ent, {"aps-environment":"production","com.apple.developer.associated-domains":["applinks:example.com"]})
            self.assertEqual(read_handoff(ios/"handoff.json").branding.features, features)
            self.assertIn("CODE_SIGN_ENTITLEMENTS", (ios/"Config.xcconfig").read_text())

    def test_default_no_optional_permissions_or_entitlements(self):
        project, proof = verified()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            android = export_android(project, proof, root/"android")
            manifest = ET.parse(android/"app/src/main/AndroidManifest.xml")
            self.assertEqual([x.get(NS+"name") for x in manifest.findall("uses-permission")], ["android.permission.INTERNET"])
            self.assertIsNone(manifest.find(".//intent-filter/data"))
            self.assertNotIn("firebase-messaging", (android/"app/build.gradle.kts").read_text())
            ios = export_ios(project, proof, root/"ios")
            self.assertFalse((ios/"App/Capabilities.entitlements").exists())
