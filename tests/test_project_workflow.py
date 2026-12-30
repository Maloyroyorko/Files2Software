from io import BytesIO
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from PIL import Image
from desktop.core.config import ProjectConfig
from desktop.core.projects import Branding, ProjectStore, ConflictError
from desktop.core.assets import normalize_icon
from desktop.core.ownership import OwnershipSession, fetch_challenge
from engines.android.exporter import export_android

def config(**updates):
    return ProjectConfig(**({
        "app_name": "Example App", "website_url": "https://example.com/",
        "android_package": "com.example.app", "ios_bundle": "com.example.app"
    } | updates))

class ProjectTests(unittest.TestCase):
    def test_crud_persistence_and_conflict(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/"local.sqlite3"
            store = ProjectStore(db)
            original = store.save(config(), Branding())
            new = store.save(config(build_number=2), Branding(dark=True), previous=original)
            self.assertEqual(ProjectStore(db).get(new.id), new)
            with self.assertRaises(ConflictError):
                store.save(config(), Branding(), previous=original)
            with self.assertRaises(ConflictError):
                store.save(config(), Branding(), previous=new)
            clone = store.save(new.config, new.branding)
            self.assertNotEqual(clone.id, new.id)
            store.delete(new)
            self.assertEqual(store.all(), [clone])

    def test_icon_normalization(self):
        stream = BytesIO()
        Image.new("RGB", (64, 64), "#abcdef").save(stream, "PNG")
        result = normalize_icon(stream.getvalue())
        with Image.open(BytesIO(result)) as image:
            self.assertEqual(image.size, (512,512))
        with self.assertRaises(ValueError): normalize_icon(b"bad image")

    def test_nonaccepted_image_formats_rejected(self):
        for fmt in ("TIFF","GIF","BMP"):
            with self.subTest(format=fmt):
                stream=BytesIO()
                Image.new("RGB",(64,64)).save(stream,fmt)
                with self.assertRaises(ValueError):
                    normalize_icon(stream.getvalue())
    def test_branding_not_executable_markup(self):
        with self.assertRaises(ValueError): Branding(accent="#fff;evil")
        self.assertEqual(Branding(splash="<Welcome>").splash, "<Welcome>")

class OwnershipTests(unittest.TestCase):
    def test_verified_config_bound_to_session(self):
        project = config()
        session = OwnershipSession.start(project)
        self.assertFalse(session.permits(project))
        with patch("desktop.core.ownership.fetch_challenge", return_value=session.token.encode()) as fetch:
            session.verify()
            fetch.assert_called_once_with("example.com")
        self.assertTrue(session.permits(project))
        self.assertFalse(session.permits(config(app_name="Changed")))

    def test_all_domains_required(self):
        project = config(allowed_domains=("example.com","www.example.com"))
        session = OwnershipSession.start(project)
        with patch("desktop.core.ownership.fetch_challenge", side_effect=[session.token.encode(), b"bad"]):
            with self.assertRaises(ValueError): session.verify()
        self.assertFalse(session.permits(project))

    def test_expired_challenge(self):
        project = config()
        session = OwnershipSession.start(project)
        session.expires = 0
        with self.assertRaises(ValueError): session.verify()

    def test_private_resolution_rejected_before_socket(self):
        private = [(socket.AF_INET,socket.SOCK_STREAM,6,"",("127.0.0.1",443))]
        with patch("desktop.core.ownership.socket.getaddrinfo",return_value=private), patch("desktop.core.ownership.socket.socket") as sock:
            with self.assertRaises(ValueError): fetch_challenge("example.com")
            sock.assert_not_called()

class ExportTests(unittest.TestCase):
    def test_export_gate_assets_and_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            project = ProjectStore(root/"db").save(config(app_name='Name & "Co"'), Branding())
            session = OwnershipSession.start(project.config)
            destination = root/"generated"
            with self.assertRaises(ValueError): export_android(project, session, destination)
            self.assertFalse(destination.exists())
            with patch("desktop.core.ownership.fetch_challenge",return_value=session.token.encode()): session.verify()
            export_android(project, session, destination)
            config_data = json.loads((destination/"app/src/main/assets/project.json").read_text())
            self.assertEqual(config_data["domains"], ["example.com"])
            manifest = ET.parse(destination/"app/src/main/AndroidManifest.xml").getroot()
            ns = "{http://schemas.android.com/apk/res/android}"
            self.assertEqual(manifest.find("application").get(ns+"usesCleartextTraffic"),"false")
            self.assertEqual([x.get(ns+"name") for x in manifest.findall("uses-permission")],["android.permission.INTERNET"])
            ET.parse(destination/"app/src/main/res/values/generated.xml")
            with self.assertRaises(FileExistsError): export_android(project, session, destination)

    def test_template_static_controls(self):
        root=Path(__file__).resolve().parents[1]/"engines/android/templates/app/src/main/java/studio/web2native/shell"
        source=(root/"MainActivity.kt").read_text()
        for required in ("allowFileAccess = false", "allowContentAccess = false", "MIXED_CONTENT_NEVER_ALLOW",
                         "handler.cancel()", "request.deny()", "setWebContentsDebuggingEnabled(false)"):
            self.assertIn(required, source)
        self.assertNotIn("addJavascriptInterface", source)
