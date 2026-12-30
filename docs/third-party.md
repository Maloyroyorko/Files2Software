# Third-party notices and source availability

Web2Native Studio source: CC0 1.0, Maloy Roy Orko | Web Security Insights. This dedication does not change dependency licenses.

The Windows candidate bundles dynamically loaded Qt/PySide6 and Shiboken libraries, Python, Pillow, Pydantic and their runtime dependencies. See the wheel notices copied into the licenses directory and the build environment inventory. The inventory may also contain build-only components. Qt for Python and Qt are distributed under their applicable LGPL/GPL/commercial alternatives; consult the included notices, retain applicable copyright and license terms, and comply with the applicable license when redistributing. The onedir layout permits replacement of the dynamically linked libraries. Obtain corresponding upstream versions and build instructions here:

- Qt: https://www.qt.io/download-open-source and https://code.qt.io/cgit/
- Qt for Python: https://code.qt.io/cgit/pyside/pyside-setup.git/
- Python: https://www.python.org/downloads/source/
- Pillow: https://github.com/python-pillow/Pillow
- Pydantic: https://github.com/pydantic/pydantic and https://github.com/pydantic/pydantic-core
- PyInstaller: https://github.com/pyinstaller/pyinstaller (bootloader exception applies per its license)
- Inno Setup: https://jrsoftware.org/isinfo.php (installer generator license)
- Optional Firebase messaging: https://github.com/firebase/firebase-android-sdk (generated Android project; not Windows runtime)

This is a release-candidate inventory, not a completed legal compliance audit. Before public stable binary distribution review exact bundled binaries, corresponding-source obligations and license notices, including transitive tooling and generated-app dependencies. Do not represent the entire distribution as CC0.

## Package evidence
The package includes a SHA-256 index of each bundled file and a license-review inventory with detected distribution notice files and missing-notice entries. CI validates the actual portable ZIP against this index and runs pip check. This assists item-level review but does not by itself resolve corresponding-source or other redistribution duties. In particular, review the exact Qt module and third-party licenses (https://doc.qt.io/qtforpython-6/licenses.html) and ensure any required corresponding source is available to recipients under the applicable terms.

## RC7 artifact review (2026-12-30)

The Windows candidate from Actions run 52734977531 was downloaded and independently checked against its SHA-256 manifest and internal file index: both artifacts and 374 portable entries verified. The build inventory recorded 26 distributions, each with detected notice files. The actual bundle also contains Qt PDF, QML/Quick and virtual keyboard libraries, Microsoft runtimes, OpenSSL, SQLite, image codecs and Python native extensions. Wheel notices are not evidence that all transitive native-library obligations have been met. Review each exact library, required source and notices before redistributing.

RC8 uses the smaller PySide6-Essentials wheel and a dedicated Windows build virtual environment. The native-components.json report matches bundled executable and library bytes to installed wheel RECORD digests where possible, and labels all unmatched origins unresolved. It does not identify embedded Python modules or native code within libraries. Review unresolved items and underlying third-party notices manually; no legal approval is inferred.
