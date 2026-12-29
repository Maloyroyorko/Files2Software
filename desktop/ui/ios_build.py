"""iOS source handoff, native Mac simulator and distribution build controls."""
from pathlib import Path
import sys
from PySide6.QtCore import Qt,QThreadPool
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QLabel,QPushButton,QLineEdit,
    QComboBox,QFileDialog,QMessageBox,QPlainTextEdit)
from desktop.ui.android_build import Task
from engines.ios.exporter import export_ios
from engines.ios.builder import build_ios,check_xcode,identities,IOSSigning

class IOSBuildDialog(QDialog):
    def __init__(self,parent,project,proof):
        super().__init__(parent)
        self.project=project;self.proof=proof;self.running=False
        self.setWindowTitle("iOS Build & Signing Manager");self.resize(620,500)
        outer=QVBoxLayout(self)
        note=QLabel("On Windows, export the Xcode project and non-secret handoff. On your trusted Mac, use Xcode 26+ or the Mac runner. Apple signing keys remain in the Mac Keychain.")
        note.setWordWrap(True);outer.addWidget(note)
        self.export_button=QPushButton("Export Xcode project + Mac handoff");self.export_button.clicked.connect(self.export);outer.addWidget(self.export_button)
        form=QFormLayout();outer.addLayout(form)
        self.team=QLineEdit();self.team.setMaxLength(10);form.addRow("Apple Team ID",self.team)
        self.style=QComboBox();self.style.addItems(["automatic","manual"]);form.addRow("Signing style",self.style)
        self.profile=QLineEdit();self.profile.setMaxLength(128);self.profile.setEnabled(False);form.addRow("Provisioning profile (manual)",self.profile)
        self.certificate=QLineEdit("Apple Distribution");self.certificate.setMaxLength(40);self.certificate.setEnabled(False);form.addRow("Distribution certificate",self.certificate)
        self.style.currentTextChanged.connect(self.style_changed)
        self.mac_buttons=[]
        for label,callback in [("Check Xcode and SDK",self.check),("List signing identities",self.list_identities),
                               ("Build unsigned simulator app",lambda:self.build(False)),
                               ("Build signed archive and IPA",lambda:self.build(True))]:
            b=QPushButton(label);b.clicked.connect(callback);b.setEnabled(sys.platform=="darwin");outer.addWidget(b);self.mac_buttons.append(b)
        self.status=QPlainTextEdit();self.status.setReadOnly(True);self.status.setPlainText("Verified domain control is required before export or build. Real distribution requires an Apple developer team, installed certificate and provisioning profile.")
        outer.addWidget(self.status,1)
        self.close_button=QPushButton("Close");self.close_button.clicked.connect(self.reject);outer.addWidget(self.close_button)

    def style_changed(self,text):
        manual=text=="manual";self.profile.setEnabled(manual);self.certificate.setEnabled(manual)

    def guarded(self,action):
        try:action()
        except (ValueError,RuntimeError,OSError) as exc:self.status.setPlainText(str(exc))

    def _verified(self):
        if not self.proof or not self.proof.permits(self.project.config):
            raise ValueError("Verify all configured domains before exporting or building")

    def export(self):
        def run():
            self._verified()
            directory=QFileDialog.getExistingDirectory(self,"Choose output parent")
            if not directory:return
            destination=Path(directory)/(self.project.config.ios_bundle+"-ios")
            export_ios(self.project,self.proof,destination)
            self.status.setPlainText("Xcode project exported to "+str(destination)+"\nTransfer only handoff.json to your trusted Mac runner, or open the source in Xcode. Reverify domains on the Mac runner.")
        self.guarded(run)

    def start(self,operation):
        if self.running:return
        self.running=True
        for button in [self.export_button,self.close_button,*self.mac_buttons]:button.setEnabled(False)
        self.status.setPlainText("Working… Xcode may take several minutes.")
        self.task=Task(operation);self.task.signals.result.connect(self.finished);QThreadPool.globalInstance().start(self.task)

    def finished(self,result,error):
        self.running=False;self.export_button.setEnabled(True);self.close_button.setEnabled(True)
        for b in self.mac_buttons:b.setEnabled(sys.platform=="darwin")
        self.status.setPlainText(error or str(result))

    def check(self):self.start(check_xcode)
    def list_identities(self):self.start(identities)

    def build(self,distribution):
        def run():
            self._verified()
            signing=None
            if distribution:
                style=self.style.currentText()
                signing=IOSSigning(self.team.text(),style,self.profile.text() if style=="manual" else "",self.certificate.text() if style=="manual" else "Apple Distribution")
                if QMessageBox.question(self,"Owner-controlled distribution","Use your configured Mac signing identity and provisioning profile to archive and export an IPA? No store upload will occur.")!=QMessageBox.StandardButton.Yes:return
            directory=QFileDialog.getExistingDirectory(self,"Choose output parent")
            if not directory:return
            config=self.project.config
            destination=Path(directory)/(config.ios_bundle+"-"+str(config.build_number)+("-ios-release" if distribution else "-ios-simulator"))
            def op():
                result=build_ios(self.project,self.proof,destination,signing=signing)
                return "Verified "+result["mode"]+" output at "+str(destination)
            self.start(op)
        self.guarded(run)

    def reject(self):
        if not self.running:super().reject()

    def closeEvent(self,event):
        if self.running:event.ignore()
        else:super().closeEvent(event)
