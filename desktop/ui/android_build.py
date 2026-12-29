"""Android toolchain and signing controls; no secrets are saved in project data."""
from pathlib import Path
from PySide6.QtCore import QObject, QRunnable, Signal, QThreadPool, Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLineEdit,QComboBox,
    QPushButton,QLabel,QFileDialog,QMessageBox)
from engines.android.toolchain import AndroidToolchain
from engines.android.signing import SigningCredentials, create_keystore, fingerprint
from engines.android.builder import build_android
from engines.android.continuity import SigningRegistry

class Signals(QObject):
    result=Signal(object,str)

class Task(QRunnable):
    def __init__(self, operation):
        super().__init__()
        self.operation=operation
        self.signals=Signals()
    def run(self):
        try:
            result=self.operation()
        except (ValueError,RuntimeError,OSError) as exc:
            self.signals.result.emit(None,str(exc))
        except Exception:
            self.signals.result.emit(None,"Operation failed; no release artifact was approved.")
        else:
            self.signals.result.emit(result,"")
        finally:
            self.operation=None

class AndroidBuildDialog(QDialog):
    def __init__(self,parent,project,proof,registry_path):
        super().__init__(parent)
        self.setWindowTitle("Android Build & Signing Manager")
        self.resize(660,540)
        self.project=project
        self.proof=proof
        self.registry=SigningRegistry(registry_path)
        self.running=False
        outer=QVBoxLayout(self)
        self.form=QFormLayout()
        outer.addLayout(self.form)
        self.jdk,self.gradle,self.sdk=[QLineEdit(v) for v in AndroidToolchain.discover()]
        for label,field,is_file in [("JDK 17 directory",self.jdk,False),("Gradle 8.11.1 launcher",self.gradle,True),("Android SDK directory",self.sdk,False)]:
            self.add_picker(label,field,is_file)
        self.keystore=QLineEdit(); self.add_picker("Owner keystore",self.keystore,True)
        self.alias=QLineEdit("release"); self.form.addRow("Alias",self.alias)
        self.store_type=QComboBox();self.store_type.addItems(["PKCS12","JKS"]);self.form.addRow("Keystore type",self.store_type)
        self.password=QLineEdit();self.password.setEchoMode(QLineEdit.EchoMode.Password);self.form.addRow("Store password",self.password)
        self.key_password=QLineEdit();self.key_password.setEchoMode(QLineEdit.EchoMode.Password);self.key_password.setPlaceholderText("Same as store password if blank")
        self.form.addRow("Key password",self.key_password)
        self.buttons=[]
        for title,actions in [
          ("Toolchain",(("Check tools",self.check),("Install SDK packages",self.install))),
          ("Signing",(("Create new PKCS12",self.create),("Inspect certificate",self.inspect))),
          ("Build",(("Build debug APK",lambda:self.build(False)),("Build signed APK + AAB",lambda:self.build(True))))]:
            row=QHBoxLayout()
            for label,fn in actions:
                b=QPushButton(label);b.clicked.connect(fn);row.addWidget(b);self.buttons.append(b)
            self.form.addRow(title,row)
        self.status=QLabel("Use trusted local tools. Passwords are not saved. Release builds require verified domains and the owner's key.")
        self.status.setWordWrap(True);self.status.setTextFormat(Qt.TextFormat.PlainText);outer.addWidget(self.status)
        self.close_button=QPushButton("Close");self.close_button.clicked.connect(self.reject);outer.addWidget(self.close_button)

    def add_picker(self,label,field,is_file):
        row=QHBoxLayout();row.addWidget(field);button=QPushButton("Browse")
        def choose():
            value=QFileDialog.getOpenFileName(self,label)[0] if is_file else QFileDialog.getExistingDirectory(self,label)
            if value:field.setText(value)
        button.clicked.connect(choose);row.addWidget(button);self.form.addRow(label,row)

    def tools(self):
        if not all(f.text().strip() for f in (self.jdk,self.gradle,self.sdk)):
            raise ValueError("Select JDK, Gradle and SDK locations")
        return AndroidToolchain(Path(self.jdk.text()),Path(self.gradle.text()),Path(self.sdk.text()))

    def credentials(self):
        if not self.keystore.text():
            raise ValueError("Choose a keystore")
        return SigningCredentials(Path(self.keystore.text()),self.alias.text(),self.password.text(),
                                  self.key_password.text() or self.password.text(),self.store_type.currentText())

    def clear_passwords(self):
        self.password.clear();self.key_password.clear()

    def guarded(self,operation):
        try: operation()
        except (ValueError,RuntimeError,OSError) as exc:
            self.clear_passwords(); self.status.setText(str(exc))

    def start(self,operation):
        if self.running:return
        self.running=True
        for b in self.buttons:b.setEnabled(False)
        self.close_button.setEnabled(False)
        self.status.setText("Working… please wait. Build tools may need to download dependencies.")
        task=Task(operation);task.signals.result.connect(self.finished)
        self.task=task
        self.clear_passwords()
        QThreadPool.globalInstance().start(task)

    def finished(self,result,error):
        self.running=False
        for b in self.buttons:b.setEnabled(True)
        self.close_button.setEnabled(True)
        self.status.setText(error or str(result))

    def reject(self):
        if not self.running:
            self.clear_passwords()
            super().reject()

    def closeEvent(self,event):
        if self.running:event.ignore()
        else:self.clear_passwords();super().closeEvent(event)

    def check(self):
        def run():
            tools=self.tools()
            def op():tools.validate();return "All required toolchain components are ready."
            self.start(op)
        self.guarded(run)

    def install(self):
        def run():
            tools=self.tools()
            if QMessageBox.question(self,"SDK installation","Install Android API 36 and build-tools 36.0.0 into the selected SDK? Applicable SDK licenses must already be accepted.")!=QMessageBox.StandardButton.Yes:return
            def op():tools.install_sdk();return "SDK components installed and toolchain verified."
            self.start(op)
        self.guarded(run)

    def create(self):
        def run():
            tools=self.tools()
            path,_=QFileDialog.getSaveFileName(self,"New owner keystore","","PKCS12 (*.p12)")
            if not path:return
            self.keystore.setText(path);self.store_type.setCurrentText("PKCS12")
            credentials=self.credentials()
            if QMessageBox.question(self,"Protect your signing key","Create a new private signing key? Back up this keystore and password securely; losing them may prevent app updates.")!=QMessageBox.StandardButton.Yes:return
            self.start(lambda:"Keystore created. SHA-256: "+create_keystore(tools,credentials))
        self.guarded(run)

    def inspect(self):
        def run():
            tools=self.tools();credentials=self.credentials()
            self.start(lambda:"Certificate SHA-256: "+fingerprint(tools,credentials))
        self.guarded(run)

    def build(self,release):
        def run():
            if not self.proof or not self.proof.permits(self.project.config):
                raise ValueError("Verify all domains for this project before building")
            tools=self.tools();credentials=self.credentials() if release else None
            directory=QFileDialog.getExistingDirectory(self,"Choose output parent")
            if not directory:return
            config=self.project.config
            destination=Path(directory)/(config.android_package+"-"+str(config.build_number)+("-release" if release else "-debug"))
            if release and QMessageBox.question(self,"Release signing","Sign both APK and AAB with this owner key? The local registry will bind this package to its certificate; this is not store approval.")!=QMessageBox.StandardButton.Yes:return
            def op():
                result=build_android(self.project,self.proof,tools,destination,signing=credentials,continuity=self.registry if release else None)
                return "Verified "+result["mode"]+" artifacts saved to "+str(destination)
            self.start(op)
        self.guarded(run)
