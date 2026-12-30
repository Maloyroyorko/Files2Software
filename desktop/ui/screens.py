from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QPainter, QColor, QFont, QPixmap
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit,
    QCheckBox, QComboBox, QDialogButtonBox, QLabel, QWidget, QMessageBox, QColorDialog, QPushButton)
from desktop.core.screens import ScreenDesign, STYLES, frames

class ScreenPreview(QWidget):
    def __init__(self, parent, icon, name, identifier, version, welcome):
        super().__init__(parent)
        self.setMinimumSize(250, 440)
        self.icon = QPixmap()
        if icon: self.icon.loadFromData(icon, "PNG")
        self.name, self.identifier, self.version, self.welcome = name, identifier, version, welcome
        self.design = ScreenDesign()
        self.mode = "startup"
        self.index = 0
        self.animation = frames("orbit")
        self.timer = QTimer(self)
        self.timer.setInterval(83)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
    def tick(self):
        self.index = (self.index + 1) % 24
        self.update()
    def configure(self, design, mode):
        self.design, self.mode = design, mode
        self.animation = frames(getattr(design, mode+"_style"))
        self.index = 0
        self.update()
    def paintEvent(self, event):
        d = self.design
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(d.background))
        w,h = self.width(),self.height()
        p.setPen(QColor(d.foreground))
        def text(value, y, size, bold=False):
            font=QFont();font.setPointSize(size);font.setBold(bold);p.setFont(font)
            p.drawText(QRectF(12,y,w-24,48), int(Qt.AlignmentFlag.AlignCenter) | int(Qt.TextFlag.TextWordWrap),value)
        if d.show_logo:
            if not self.icon.isNull():
                p.drawPixmap(QRectF(w/2-36,48,72,72),self.icon,QRectF(self.icon.rect()))
            else: text("APP",60,18,True)
        text(self.name or "Application",134,15,True)
        text(self.welcome if self.mode=="startup" else d.loading_text if self.mode=="loading" else d.farewell_text,183,11)
        p.setPen(Qt.PenStyle.NoPen)
        for kind,x,y,a,b,opacity in self.animation[self.index if d.animate else 0]:
            color=QColor(d.foreground);color.setAlphaF(opacity);p.setBrush(color)
            rect=QRectF(w/2-45+x*.9,237+y*.9,a*.9,b*.9)
            if kind==0:p.drawEllipse(rect)
            else:p.drawRect(rect)
        p.setPen(QColor(d.foreground))
        text(" · ".join(v for v in (self.identifier if d.show_identifier else "",self.version if d.show_version else "") if v),330,9)
        text(d.social,374,9)

class ScreenEditor(QDialog):
    def __init__(self, parent, design, icon, name, identifier, version, welcome, ios_identifier=""):
        super().__init__(parent)
        self.setWindowTitle("Loading & farewell screen designer")
        self.resize(790,610)
        self.design=design
        self.welcome=welcome
        self.identifiers=(identifier,ios_identifier)
        layout=QHBoxLayout(self)
        left=QVBoxLayout();layout.addLayout(left,1)
        form=QFormLayout();left.addLayout(form)
        self.fields={}
        for key,label in (("startup","Opening screen"),("loading","Page loading screen"),("farewell","Farewell / exit screen"),("show_logo","Show app logo"),("show_identifier","Show package / bundle ID"),("show_version","Show version"),("animate","Enable motion")):
            field=QCheckBox();field.setChecked(getattr(design,key));self.fields[key]=field;form.addRow(label,field);field.toggled.connect(self.refresh)
        for mode in ("startup","loading","farewell"):
            key=mode+"_style";field=QComboBox();field.addItems([s.title() for s in STYLES]);field.setCurrentIndex(STYLES.index(getattr(design,key)));self.fields[key]=field;form.addRow(mode.title()+" animation",field);field.currentIndexChanged.connect(self.refresh)
        for key,label in (("background","Background"),("foreground","Text / animation"),("loading_text","Loading message"),("farewell_text","Farewell message"),("social","Social handles / credit")):
            field=QLineEdit(getattr(design,key));field.setMaxLength(7 if key in {"background","foreground"} else 120 if key=="social" else 80);self.fields[key]=field
            if key in {"background","foreground"}:
                row=QHBoxLayout();row.addWidget(field);button=QPushButton("Choose");row.addWidget(button)
                def pick(checked=False, target=field):
                    color=QColorDialog.getColor(QColor(target.text()),self)
                    if color.isValid():target.setText(color.name())
                button.clicked.connect(pick);form.addRow(label,row)
            else:form.addRow(label,field)
            field.textChanged.connect(self.refresh)
        self.welcome_field=QLineEdit(welcome);self.welcome_field.setMaxLength(80);form.addRow("Opening message",self.welcome_field);self.welcome_field.textChanged.connect(self.refresh)
        self.platform=QComboBox();self.platform.addItems(["Android","iOS"]);form.addRow("Preview platform",self.platform);self.platform.currentIndexChanged.connect(self.refresh)
        self.mode=QComboBox();self.mode.addItems(["Opening","Loading","Farewell"]);form.addRow("Preview screen",self.mode)
        self.mode.currentIndexChanged.connect(self.refresh)
        hint=QLabel("Social handles are displayed as plain text. Preview is offline; animations respect the generated app’s motion setting.")
        hint.setWordWrap(True);left.addWidget(hint)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save);buttons.rejected.connect(self.reject);left.addWidget(buttons)
        self.preview=ScreenPreview(self,icon,name,identifier,version,welcome);layout.addWidget(self.preview,1)
        self.refresh()
    def value(self):
        return ScreenDesign(**{k:w.isChecked() if isinstance(w,QCheckBox) else STYLES[w.currentIndex()] if isinstance(w,QComboBox) else w.text() for k,w in self.fields.items()})
    def refresh(self,*_):
        if not hasattr(self,"preview"):return
        try:
            self.preview.welcome=self.welcome_field.text()
            self.preview.identifier=self.identifiers[self.platform.currentIndex()]
            self.preview.configure(self.value(),("startup","loading","farewell")[self.mode.currentIndex()])
        except ValueError:pass
    def save(self):
        try:
            value=self.welcome_field.text()
            if value and not value.isprintable():raise ValueError("Opening message must be printable")
            self.design=self.value();self.welcome=value;self.accept()
        except ValueError:QMessageBox.warning(self,"Invalid screen settings","Use valid color codes with sufficient contrast, printable messages, and supported animation styles.")
