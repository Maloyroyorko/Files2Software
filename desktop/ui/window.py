"""Desktop project editor and Android source export workflow."""
from pathlib import Path
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Qt, Signal, QStandardPaths
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QFormLayout, QLineEdit, QSpinBox, QListWidget, QPushButton, QLabel, QCheckBox,
    QFileDialog, QMessageBox, QColorDialog, QPlainTextEdit, QGroupBox, QScrollArea, QDialog, QDialogButtonBox)
from pydantic import ValidationError
from desktop.core.config import ProjectConfig
from desktop.version import VERSION
from desktop.core.projects import ProjectStore, Branding, MobileFeatures
from desktop.core.screens import ScreenDesign
from desktop.core.assets import normalize_icon, MAX_IMAGE_BYTES
from desktop.core.ownership import OwnershipSession, PATH
from engines.android.exporter import export_android

class JobSignals(QObject):
    result = Signal(object, str)

class VerifyJob(QRunnable):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.signals = JobSignals()

    def run(self):
        try:
            self.session.verify()
            message = ""
        except Exception:
            message = "Verification failed. Confirm DNS, HTTPS, text/plain response and challenge content."
        self.signals.result.emit(self.session, message)

class Window(QMainWindow):
    def __init__(self, store):
        super().__init__()
        product_icon = Path(__file__).resolve().parents[2] / "windows_packaging/generated/Web2Native.ico"
        if product_icon.is_file():
            self.setWindowIcon(QIcon(str(product_icon)))
        self.store = store
        self.current = None
        self.proof = None
        self.icon_bytes = None
        self.mobile_features = MobileFeatures()
        self.screen_design = ScreenDesign()
        self.setWindowTitle(f"Web2Native Studio {VERSION} | Files2Software")
        self.resize(1180, 780)
        root = QWidget()
        layout = QHBoxLayout(root)
        sidebar = QVBoxLayout()
        sidebar.addWidget(QLabel("WEB2NATIVE STUDIO"))
        sidebar.addWidget(QLabel("Projects"))
        self.projects = QListWidget()
        self.projects.itemClicked.connect(self.open_project)
        sidebar.addWidget(self.projects, 1)
        for label, action in [("New project", self.new_project), ("Import configuration", self.import_config),
                              ("Duplicate project", self.duplicate), ("Delete project", self.delete)]:
            button = QPushButton(label); button.clicked.connect(action); sidebar.addWidget(button)
        sidebar.addWidget(QLabel("Maloy Roy Orko\nWeb Security Insights"))
        left = QWidget(); left.setObjectName("Sidebar"); left.setLayout(sidebar); left.setFixedWidth(240)
        layout.addWidget(left)
        body = QWidget(); content = QVBoxLayout(body)
        heading = QLabel("Application configuration")
        heading.setStyleSheet("font-size:24px;font-weight:700;")
        content.addWidget(heading)
        form = QFormLayout()
        self.fields = {}
        for key, label in [("app_name", "Application name"), ("website_url", "Website HTTPS URL"),
            ("android_package", "Android package"), ("ios_bundle", "iOS bundle"), ("version_name", "Version"),
            ("allowed_domains", "Verified domains")]:
            field = QLineEdit(); field.setMaxLength(2048)
            self.fields[key] = field; form.addRow(label, field)
        self.fields["allowed_domains"].setPlaceholderText("Optional; comma-separated, include website host")
        self.build = QSpinBox(); self.build.setRange(1, 2_100_000_000); form.addRow("Build number", self.build)
        content.addLayout(form)
        brand = QGroupBox("Branding"); bform = QFormLayout(brand)
        self.accent = QLineEdit("#222222"); self.accent.setMaxLength(7)
        pick = QPushButton("Choose color"); pick.clicked.connect(self.choose_color)
        colorbox = QHBoxLayout(); colorbox.addWidget(self.accent); colorbox.addWidget(pick)
        bform.addRow("Accent", colorbox)
        self.splash = QLineEdit("Welcome"); self.splash.setMaxLength(80)
        bform.addRow("Splash message", self.splash)
        self.dark = QCheckBox("Dark native chrome"); bform.addRow(self.dark)
        iconrow = QHBoxLayout()
        icon = QPushButton("Import PNG/JPEG icon"); icon.clicked.connect(self.choose_icon)
        clear = QPushButton("Clear icon"); clear.clicked.connect(self.clear_icon)
        iconrow.addWidget(icon); iconrow.addWidget(clear); bform.addRow("App icon", iconrow)
        features = QPushButton("Native features and notifications"); features.clicked.connect(self.edit_features); bform.addRow(features)
        screens = QPushButton("Loading & farewell screen designer"); screens.clicked.connect(self.edit_screens); bform.addRow(screens)
        content.addWidget(brand)
        actions = QHBoxLayout()
        save = QPushButton("Save project"); save.setObjectName("Primary"); save.clicked.connect(self.save)
        challenge = QPushButton("Create ownership challenge"); challenge.clicked.connect(self.challenge)
        self.verify_button = QPushButton("Verify domains"); self.verify_button.clicked.connect(self.verify)
        actions.addWidget(save); actions.addWidget(challenge); actions.addWidget(self.verify_button)
        content.addLayout(actions)
        self.challenge_text = QPlainTextEdit(); self.challenge_text.setReadOnly(True); self.challenge_text.setMaximumHeight(115)
        self.challenge_text.setPlaceholderText("Ownership verification instructions appear here.")
        content.addWidget(self.challenge_text)
        self.export_button = QPushButton("Export Android source (not APK)")
        self.export_button.setObjectName("Primary"); self.export_button.clicked.connect(self.export); content.addWidget(self.export_button)
        self.android_button = QPushButton("Android build & signing manager")
        self.android_button.clicked.connect(self.android_manager); content.addWidget(self.android_button)
        self.ios_button = QPushButton("iOS build & signing manager")
        self.ios_button.clicked.connect(self.ios_manager); content.addWidget(self.ios_button)
        compliance = QPushButton("Export store-readiness report"); compliance.clicked.connect(self.compliance_report); content.addWidget(compliance)
        self.notice = QLabel("Verify your domains before exporting or building. Store review is separate.")
        self.notice.setTextFormat(Qt.TextFormat.PlainText); self.notice.setWordWrap(True); content.addWidget(self.notice)
        content.addStretch()
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(body)
        layout.addWidget(scroll, 1)
        preview = QGroupBox("Mobile branding preview")
        preview.setFixedWidth(245); pv = QVBoxLayout(preview)
        self.preview_icon = QLabel(); self.preview_icon.setFixedSize(80, 80); self.preview_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pv.addWidget(self.preview_icon, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.preview_title = QLabel(); self.preview_title.setWordWrap(True)
        self.preview_title.setTextFormat(Qt.TextFormat.PlainText)
        self.preview_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pv.addWidget(self.preview_title)
        self.preview_splash = QLabel(); self.preview_splash.setWordWrap(True)
        self.preview_splash.setTextFormat(Qt.TextFormat.PlainText)
        self.preview_splash.setAlignment(Qt.AlignmentFlag.AlignCenter); pv.addWidget(self.preview_splash)
        self.preview_toolbar = QLabel("Back      Home      Refresh"); self.preview_toolbar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pv.addWidget(self.preview_toolbar)
        hint = QLabel("Offline preview only\nWebsite is not loaded here.")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter); hint.setWordWrap(True)
        pv.addWidget(hint, 1); layout.addWidget(preview)
        self.preview = preview
        self.setCentralWidget(root)
        self.setStyleSheet("""
            QWidget {font-size:13px;color:#202020;background:#fafafa;}
            QWidget#Sidebar {background:#f0f0f0;border-radius:9px;}
            QLineEdit,QSpinBox,QPlainTextEdit,QListWidget {background:white;border:1px solid #d0d0d0;border-radius:5px;padding:7px;}
            QPushButton {background:white;border:1px solid #cccccc;border-radius:5px;padding:8px;}
            QPushButton:hover {background:#eeeeee;}
            QPushButton#Primary {background:#202020;color:white;border:1px solid #202020;}
            QPushButton:disabled,QPushButton#Primary:disabled {background:#e8e8e8;color:#888888;border-color:#d5d5d5;}
            QGroupBox {font-weight:600;margin-top:12px;border:1px solid #d0d0d0;border-radius:7px;}
            QGroupBox::title {padding:0 6px;}
            """)
        for field in self.fields.values(): field.textChanged.connect(self.edited)
        self.build.valueChanged.connect(self.edited)
        self.accent.textChanged.connect(self.update_preview)
        self.splash.textChanged.connect(self.update_preview)
        self.dark.toggled.connect(self.update_preview)
        self.reload(); self.new_project()

    def message(self, content):
        self.notice.setText(content)

    def guarded(self, function):
        try:
            return function()
        except ValidationError:
            self.message("Invalid configuration. Check URL, app name, identifiers, version and domains.")
        except (ValueError, OSError, KeyError, RuntimeError) as exc:
            self.message(str(exc))
        except Exception:
            self.message("Operation failed. Review the input or reopen the project.")

    def config(self):
        data = {key: field.text() for key, field in self.fields.items()}
        data["allowed_domains"] = tuple(x.strip() for x in data["allowed_domains"].split(",") if x.strip())
        return ProjectConfig(**data, build_number=self.build.value())

    def edit_features(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Native mobile features")
        form = QFormLayout(dialog)
        fields = {}
        for key, label in [("deep_links", "Verified app / universal links"), ("sharing", "Native page sharing"),
                           ("files", "Document picker and text export"), ("offline", "Bookmarks and offline text"),
                           ("ios_push", "Apple push notifications (APNs)")]:
            widget = QCheckBox(); widget.setChecked(getattr(self.mobile_features, key))
            form.addRow(label, widget); fields[key] = widget
        for key, label in [("firebase_app_id", "Firebase Android app ID"), ("firebase_project", "Firebase project ID"),
                           ("firebase_sender", "Firebase sender ID"), ("firebase_api_key", "Firebase public API key"),
                           ("privacy_url", "Privacy policy HTTPS URL"), ("deletion_url", "Account deletion HTTPS URL")]:
            widget = QLineEdit(getattr(self.mobile_features, key)); form.addRow(label, widget); fields[key] = widget
        notice = QLabel("Leave all Firebase fields blank to disable Android push. Never enter server keys or APNs private keys. Links require hosting association files.")
        notice.setWordWrap(True); form.addRow(notice)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.rejected.connect(dialog.reject)
        def accept():
            try:
                self.mobile_features = MobileFeatures(**{k: w.isChecked() if isinstance(w, QCheckBox) else w.text().strip() for k,w in fields.items()})
                dialog.accept()
            except ValidationError:
                QMessageBox.warning(dialog, "Invalid features", "Check the HTTPS policy links and public notification configuration.")
        buttons.accepted.connect(accept); form.addRow(buttons); dialog.exec()

    def edit_screens(self):
        from desktop.ui.screens import ScreenEditor
        dlg = ScreenEditor(self, self.screen_design, self.icon_bytes, self.fields["app_name"].text(), self.fields["android_package"].text(), self.fields["version_name"].text(), self.splash.text(), self.fields["ios_bundle"].text())
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.screen_design = dlg.design
            self.splash.setText(dlg.welcome)
            self.edited()
        dlg.deleteLater()

    def branding(self):
        return Branding(accent=self.accent.text(), splash=self.splash.text(), dark=self.dark.isChecked(), features=self.mobile_features, screens=self.screen_design)

    def reload(self):
        self.projects.clear()
        self.records = self.store.all()
        for record in self.records: self.projects.addItem(record.config.app_name)

    def fill(self, config, brand, icon=None):
        for key, field in self.fields.items():
            value = getattr(config, key)
            field.setText(", ".join(value) if key == "allowed_domains" else str(value))
        self.build.setValue(config.build_number)
        self.mobile_features = brand.features
        self.screen_design = brand.screens
        self.accent.setText(brand.accent); self.splash.setText(brand.splash); self.dark.setChecked(brand.dark)
        self.icon_bytes = icon
        self.edited(); self.update_preview()

    def new_project(self):
        self.current = None
        for field in self.fields.values(): field.clear()
        self.fields["version_name"].setText("1.0.0")
        self.build.setValue(1)
        self.mobile_features = MobileFeatures()
        self.screen_design = ScreenDesign()
        self.accent.setText("#222222"); self.splash.setText("Welcome"); self.dark.setChecked(False)
        self.icon_bytes = None; self.edited(); self.update_preview()

    def open_project(self, item):
        self.current = self.records[self.projects.row(item)]
        self.fill(self.current.config, self.current.branding, self.current.icon)
        self.message("Project loaded. Ownership must be verified again.")

    def edited(self, *_):
        self.proof = None
        self.challenge_text.clear()
        self.export_button.setEnabled(False)
        self.update_preview()

    def update_preview(self, *_):
        self.preview_title.setText(self.fields["app_name"].text() or "Application name")
        self.preview_splash.setText(self.splash.text())
        color = self.accent.text()
        if len(color) == 7 and color[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in color[1:]):
            self.preview_toolbar.setStyleSheet(f"background:{color};color:white;padding:10px;")
        self.preview.setStyleSheet("QGroupBox{background:#222;color:white;} QLabel{color:white;}" if self.dark.isChecked() else "QGroupBox{background:#f5f5f5;color:#222;} QLabel{color:#222;}")
        if self.icon_bytes:
            pix = QPixmap(); pix.loadFromData(self.icon_bytes, "PNG")
            self.preview_icon.setPixmap(pix.scaled(80,80,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        else:
            self.preview_icon.clear(); self.preview_icon.setText("APP")

    def choose_color(self):
        color = QColorDialog.getColor(parent=self)
        if color.isValid(): self.accent.setText(color.name())

    def choose_icon(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Choose icon", "", "Images (*.png *.jpg *.jpeg)")
        if filename:
            def run():
                with open(filename, "rb") as handle: raw = handle.read(MAX_IMAGE_BYTES+1)
                self.icon_bytes = normalize_icon(raw); self.update_preview()
            self.guarded(run)

    def clear_icon(self):
        self.icon_bytes = None; self.update_preview()

    def save(self):
        def run():
            self.current = self.store.save(self.config(), self.branding(), self.icon_bytes, self.current)
            self.reload(); self.message("Project saved.")
        self.guarded(run)

    def duplicate(self):
        def run():
            self.current = self.store.save(self.config(), self.branding(), self.icon_bytes)
            self.edited(); self.reload(); self.message("Project copied; ownership not inherited.")
        self.guarded(run)

    def delete(self):
        if self.current and QMessageBox.question(self, "Delete project", "Delete this saved project?") == QMessageBox.StandardButton.Yes:
            def run():
                self.store.delete(self.current); self.new_project(); self.reload()
            self.guarded(run)

    def import_config(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Import configuration", "", "JSON (*.json)")
        if filename:
            def run():
                with open(filename,"rb") as handle: raw = handle.read(65537)
                if len(raw)>65536: raise ValueError("Configuration file too large")
                config = ProjectConfig.model_validate_json(raw)
                self.current = None; self.fill(config, Branding()); self.message("Imported as a new unverified project.")
            self.guarded(run)

    def challenge(self):
        def run():
            self.proof = OwnershipSession.start(self.config())
            self.export_button.setEnabled(False)
            self.challenge_text.setPlainText("To confirm control, create a text/plain file with this exact token at each URL below. Challenge valid for 15 minutes.\n" + "\n".join("https://"+host+PATH for host in self.proof.domains) + "\nToken: "+self.proof.token)
            self.message("Challenge generated. Only verify sites you are authorized to publish.")
        self.guarded(run)

    def verify(self):
        if not self.proof:
            self.message("Create an ownership challenge first."); return
        if QMessageBox.question(self, "Confirm authorization", "Do you own or have permission to publish all configured domains?") != QMessageBox.StandardButton.Yes:
            return
        self.verify_button.setEnabled(False)
        job = VerifyJob(self.proof)
        job.signals.result.connect(self.verify_done)
        self.active_job = job
        QThreadPool.globalInstance().start(job)

    def verify_done(self, session, message):
        self.verify_button.setEnabled(True)
        if session is not self.proof: return
        if message:
            self.export_button.setEnabled(False); self.message(message); return
        self.guarded(lambda: self.export_button.setEnabled(session.permits(self.config())))
        self.message("Domain control verified for this configuration. Store review is separate.")

    def compliance_report(self):
        def run():
            from desktop.core.compliance import write_report
            from desktop.core.projects import Project
            path, _ = QFileDialog.getSaveFileName(self, "Export store-readiness report", "store-readiness.json", "JSON (*.json)")
            if not path:
                return
            project = Project("report", 1, self.config(), self.branding(), self.icon_bytes)
            write_report(project, self.proof, Path(path))
            self.message("Store preflight saved. Owner review and platform approval are still required.")
        self.guarded(run)

    def ios_manager(self):
        def run():
            from desktop.ui.ios_build import IOSBuildDialog
            config=self.config()
            self.current=self.store.save(config,self.branding(),self.icon_bytes,self.current)
            self.reload()
            dialog=IOSBuildDialog(self,self.current,self.proof)
            dialog.exec()
        self.guarded(run)

    def android_manager(self):
        def run():
            from desktop.ui.android_build import AndroidBuildDialog
            config=self.config()
            self.current=self.store.save(config,self.branding(),self.icon_bytes,self.current)
            self.reload()
            dialog=AndroidBuildDialog(self,self.current,self.proof,self.store.path)
            dialog.exec()
        self.guarded(run)

    def export(self):
        def run():
            config = self.config()
            if not self.proof or not self.proof.permits(config):
                raise ValueError("Verify the current project first")
            directory = QFileDialog.getExistingDirectory(self, "Choose parent directory")
            if not directory: return
            self.current = self.store.save(config, self.branding(), self.icon_bytes, self.current)
            destination = Path(directory) / (config.android_package + "-android")
            export_android(self.current, self.proof, destination)
            self.reload(); self.message(f"Android source exported to {destination}. Use the Android build manager for APK/AAB generation.")
        self.guarded(run)

def run():
    app = QApplication([])
    app.setOrganizationName("Web Security Insights")
    app.setApplicationName("Web2Native Studio")
    base = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    window = Window(ProjectStore(base / "projects.sqlite3"))
    window.show()
    return app.exec()
