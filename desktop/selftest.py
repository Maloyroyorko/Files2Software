"""Offline packaged-GUI smoke test; never verifies external domains or creates owner keys."""
from pathlib import Path
import tempfile

def run():
    from PySide6.QtWidgets import QApplication
    from desktop.core.projects import ProjectStore
    from desktop.ui.window import Window
    from engines.android.exporter import TEMPLATE as ANDROID
    from engines.ios.exporter import TEMPLATE as IOS
    from engines.android import signing
    required = [
        ANDROID / "app/src/main/AndroidManifest.xml",
        ANDROID.parent / "optional/FcmPush.kt",
        ANDROID / "app/src/main/res/xml/data_extraction_rules.xml",
        Path(signing.__file__).with_name("VerifyBundle.java"),
        IOS / "App/PrivacyInfo.xcprivacy",
        IOS / "Web2Native.xcodeproj/project.pbxproj",
    ]
    if not all(p.is_file() for p in required):
        return 2
    app = QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as directory:
        window = Window(ProjectStore(Path(directory)/"smoke.sqlite3"))
        window.show()
        app.processEvents()
        for key, value in {"app_name":"Packaging fixture", "website_url":"https://example.com/",
                           "android_package":"com.example.packaging", "ios_bundle":"com.example.packaging"}.items():
            window.fields[key].setText(value)
        window.save()
        if len(window.store.all()) != 1 or window.export_button.isEnabled():
            return 3
        window.challenge()
        if window.proof is None or window.proof.verified:
            return 4
        window.close()
        app.processEvents()
    return 0
