import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
import tempfile
import unittest
from PySide6.QtWidgets import QApplication
from desktop.core.projects import ProjectStore
from desktop.ui.window import Window

APP = QApplication.instance() or QApplication([])

class GuiTests(unittest.TestCase):
    def test_gui_start_save_and_challenge(self):
        app = APP
        with tempfile.TemporaryDirectory() as folder:
            window = Window(ProjectStore(Path(folder)/"db"))
            window.show()
            app.processEvents()
            for name,value in {"app_name":"Test app","website_url":"https://example.com/", "android_package":"com.example.app","ios_bundle":"com.example.app"}.items():
                window.fields[name].setText(value)
            window.save()
            self.assertEqual(len(window.store.all()),1)
            self.assertFalse(window.export_button.isEnabled())
            window.challenge()
            self.assertIsNotNone(window.proof)
            self.assertIn("https://example.com/.well-known",window.challenge_text.toPlainText())
            window.fields["app_name"].setText("Changed")
            self.assertIsNone(window.proof)
            self.assertFalse(window.export_button.isEnabled())
            window.close()
            window.deleteLater()
            app.processEvents()

    def test_android_manager_uses_masked_passwords(self):
        from desktop.ui.android_build import AndroidBuildDialog
        from PySide6.QtWidgets import QLineEdit
        from desktop.core.config import ProjectConfig
        from desktop.core.projects import Branding, Project
        app=APP
        config=ProjectConfig(app_name="Fixture",website_url="https://example.com/",android_package="com.example.fixture",ios_bundle="com.example.fixture")
        with tempfile.TemporaryDirectory() as folder:
            dialog=AndroidBuildDialog(None,Project("test",1,config,Branding()),None,Path(folder)/"db")
            self.assertEqual(dialog.password.echoMode(),QLineEdit.EchoMode.Password)
            self.assertEqual(dialog.key_password.echoMode(),QLineEdit.EchoMode.Password)
            dialog.password.setText("fixture-password")
            dialog.reject()
            self.assertEqual(dialog.password.text(),"")
            dialog.deleteLater()
            app.processEvents()

    def test_ios_manager_disables_mac_build_on_non_mac(self):
        from desktop.ui.ios_build import IOSBuildDialog
        from tests.test_ios import fixture
        from unittest.mock import patch
        app=APP
        project,proof=fixture()
        with patch("desktop.ui.ios_build.sys.platform","win32"):
            dialog=IOSBuildDialog(None,project,proof)
            self.assertTrue(dialog.export_button.isEnabled())
            self.assertTrue(all(not button.isEnabled() for button in dialog.mac_buttons))
            dialog.close()
            dialog.deleteLater()
            app.processEvents()

    def test_screen_designer_live_preview(self):
        from desktop.core.screens import ScreenDesign, STYLES
        from desktop.ui.screens import ScreenEditor
        dialog=ScreenEditor(None,ScreenDesign(),None,"Fixture","com.example.android","1.0.0","Welcome","com.example.ios")
        dialog.show()
        for style in range(len(STYLES)):
            dialog.fields["startup_style"].setCurrentIndex(style)
            APP.processEvents()
            self.assertFalse(dialog.preview.grab().isNull())
        dialog.platform.setCurrentIndex(1)
        dialog.fields["social"].setText("@owner")
        dialog.fields["farewell"].setChecked(True)
        dialog.mode.setCurrentIndex(2)
        APP.processEvents()
        self.assertEqual(dialog.preview.identifier,"com.example.ios")
        self.assertEqual(dialog.value().social,"@owner")
        self.assertTrue(dialog.value().farewell)
        dialog.close()
        dialog.deleteLater()
        APP.processEvents()
