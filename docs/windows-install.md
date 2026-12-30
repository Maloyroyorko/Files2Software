# Windows package and installation

Version 1.0.0-rc.6 | Maloy Roy Orko – Web Security Insights.

Download the **windows-release-candidate** artifact from a successful GitHub Actions run. It contains the portable ZIP, setup EXE, SHA256SUMS.txt and release-manifest.json.
Verify checksums against the manifest via PowerShell:

```powershell
Get-FileHash .\Web2Native-Studio-1.0.0-rc.6-Setup-x64.exe -Algorithm SHA256
Get-FileHash .\Web2Native-Studio-1.0.0-rc.6-Portable-x64.zip -Algorithm SHA256
```

Use the verified setup EXE for a per-user installation (no admin required), or extract the entire portable ZIP and run Web2Native/Web2Native.exe. Do not move the EXE out of its folder. This candidate is not Authenticode-signed; verify its origin and hash, and do not bypass operating-system security warnings. Uninstall via Windows Apps or the included uninstaller; local projects remain in user application data.

No Python installation is needed for the packaged editor. Android binary generation still requires trusted JDK 17, Gradle 8.11.1 and Android SDK 36. iOS signing/building requires an owner-controlled Mac, Xcode and appropriate Apple signing account. Never upload keystores, private keys or passwords. See README for project and verification steps.

Build from trusted source on Windows x64 with Python 3.12, Inno Setup 6 and:
```powershell
python -m pip install -r windows_packaging/requirements-build.txt
.\windows_packaging\build-windows.ps1
```
The script builds and launches both the portable and installed program in an offline self-test, then uninstalls the temporary test instance. Outputs are in dist/release. Never distribute a failed or incomplete build.
