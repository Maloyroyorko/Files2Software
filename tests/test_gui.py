import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
import tempfile
import unittest
from PySide6.QtWidgets import QApplication
from desktop.core.projects import ProjectStore
from desktop.ui.window import Window

class GuiTests(unittest.TestCase):
    def test_gui_start_save_and_challenge(self):
        app = QApplication.instance() or QApplication([])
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
