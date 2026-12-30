# PyInstaller onedir build: Qt dependencies remain replaceable DLLs.
from pathlib import Path
root = Path(SPECPATH).parent
datas = [
    (str(root / "windows_packaging/generated/Web2Native.ico"), "windows_packaging/generated"),
    (str(root / "engines/android/templates"), "engines/android/templates"),
    (str(root / "engines/android/optional"), "engines/android/optional"),
    (str(root / "engines/android/VerifyBundle.java"), "engines/android"),
    (str(root / "engines/ios/templates"), "engines/ios/templates"),
]
a = Analysis([str(root / "gui.py")], pathex=[str(root)], binaries=[], datas=datas,
             hiddenimports=["desktop.selftest"], hookspath=[], runtime_hooks=[], excludes=["tkinter", "PyQt5", "PyQt6"],
             noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Web2Native",
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=False, icon=str(root / "windows_packaging/generated/Web2Native.ico"))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Web2Native")
