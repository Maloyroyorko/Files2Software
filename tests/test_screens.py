import json
import math
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from pydantic import ValidationError
from desktop.core.screens import STYLES, ScreenDesign, frames
from desktop.core.projects import Branding, ProjectStore
from engines.android.exporter import export_android
from engines.ios.exporter import export_ios, read_handoff
from tests.test_android_build import verified

class ScreenTests(unittest.TestCase):
    def test_fifteen_distinct_bounded_styles(self):
        self.assertEqual(len(STYLES),15)
        all_frames=[]
        for style in STYLES:
            sequence=frames(style)
            self.assertEqual(len(sequence),24)
            self.assertGreater(len({json.dumps(f) for f in sequence}),1)
            for frame in sequence:
                self.assertLessEqual(len(frame),16)
                for kind,x,y,w,h,alpha in frame:
                    self.assertIn(kind,(0,1))
                    self.assertTrue(all(math.isfinite(v) for v in (x,y,w,h,alpha)))
                    self.assertTrue(0<=x<=100 and 0<=y<=100 and 0<=w<=100 and 0<=h<=100)
                    self.assertTrue(0<=alpha<=1)
            all_frames.append(json.dumps(sequence))
        self.assertEqual(len(set(all_frames)),15)
    def test_old_branding_defaults(self):
        legacy=Branding.model_validate({"accent":"#222222","splash":"Welcome","dark":False})
        self.assertEqual(legacy.screens.startup_style,"orbit")
    def test_invalid_settings_rejected(self):
        for bad in ({"loading_style":"external"}, {"social":"a\nB"}, {"social":"x"*121},
                    {"background":"url(https://example.com)"}, {"foreground":"#FFFFFF"},
                    {"unknown":"javascript"}, {"animate":"yes"}):
            with self.subTest(bad=bad),self.assertRaises(ValidationError):ScreenDesign(**bad)
    def test_export_handoff_plain_data(self):
        project,proof=verified()
        design=ScreenDesign(startup_style="shimmer",loading_style="grid",farewell_style="wave",
                            farewell=True,show_identifier=True,social="@owner <example>",animate=False)
        project=replace(project,branding=Branding(screens=design))
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            store=ProjectStore(root/"db.sqlite")
            saved=store.save(project.config,project.branding)
            self.assertEqual(store.get(saved.id).branding.screens,design)
            android=export_android(project,proof,root/"android")
            ios=export_ios(project,proof,root/"ios")
            for path,identifier in ((android/"app/src/main/assets/project.json",project.config.android_package),(ios/"App/ProjectConfig.json",project.config.ios_bundle)):
                data=json.loads(path.read_text())["screens"]
                self.assertEqual(data["identifier"],identifier)
                self.assertEqual(data["social"],"@owner <example>")
                self.assertEqual(set(data["frames"]),{"shimmer","grid","wave"})
                self.assertFalse(data["animate"])
            self.assertEqual(read_handoff(ios/"handoff.json").branding.screens,design)
            self.assertTrue((ios/"App/Assets.xcassets/BrandLogo.imageset/logo.png").exists())
    def test_native_screen_loading_does_not_use_webview_or_network(self):
        root=Path(__file__).resolve().parents[1]
        android=(root/"engines/android/templates/app/src/main/java/studio/web2native/shell/BrandScreen.kt").read_text()
        swift=(root/"engines/ios/templates/App/WebViewController.swift").read_text()
        self.assertNotIn("WebView",android)
        self.assertNotIn("http",android)
        self.assertIn("postDelayed(dismiss, 6000)",android)
        self.assertIn("UIAccessibility.isReduceMotionEnabled",swift)
        self.assertIn("deadline: .now() + 6",swift)
        self.assertNotIn("exit(0)",swift)
