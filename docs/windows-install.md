# Windows package and installation

Version 1.0.0-rc.9 | Maloy Roy Orko – Web Security Insights.

### Online installer (recommended after release publication)

Download only `Web2Native-Studio-1.0.0-rc.9-WebSetup-x64.exe` from the matching published GitHub Release. Run it and select Install; it downloads the exact offline installer over HTTPS, verifies the embedded SHA-256 digest, and opens the offline setup wizard. No Python or Git installation is required. It does not download executable code from a moving branch or run an arbitrary script. If the release is private, unpublished or the asset is missing, the downloader fails without launching it. The standalone web installer is not an alternative to a trusted publisher signature.

In the installation wizard:
1. Choose Browse to select a writable local folder, for example `D:\Applications\Web2Native Studio` or `E:\Software\Web2Native Studio`. The default is a per-user folder; administrator privileges are not requested. Protected directories are not supported without appropriate existing permissions. Project data remains in the normal Windows user application-data folder.
2. Select whether to create Start menu and desktop shortcuts. Desktop shortcuts are opt-in.
3. Review the destination and selections, install, then choose whether to launch the application.

### Offline and portable installation

Download the **windows-release-candidate** artifact. It contains the portable ZIP, offline setup EXE, web setup EXE, SHA256SUMS.txt and release-manifest.json. For testing unpublished candidates, use the offline installer; the web installer only works once its versioned release assets become public.
Verify checksums against the manifest via PowerShell:

```powershell
Get-FileHash .\Web2Native-Studio-1.0.0-rc.9-Setup-x64.exe -Algorithm SHA256
Get-FileHash .\Web2Native-Studio-1.0.0-rc.9-Portable-x64.zip -Algorithm SHA256
Get-FileHash .\Web2Native-Studio-1.0.0-rc.9-WebSetup-x64.exe -Algorithm SHA256
```

Use the verified setup EXE for a per-user installation (no admin required), or extract the entire portable ZIP and run Web2Native/Web2Native.exe. Do not move the EXE out of its folder. This candidate is not Authenticode-signed; verify its origin and hash, and do not bypass operating-system security warnings. Uninstall via Windows Apps or the included uninstaller; local projects remain in user application data.

No Python installation is needed for the packaged editor. Android binary generation still requires trusted JDK 17, Gradle 8.11.1 and Android SDK 36. iOS signing/building requires an owner-controlled Mac, Xcode and appropriate Apple signing account. Never upload keystores, private keys or passwords. See README for project and verification steps.

Build from trusted source on a clean Windows x64 build machine with no existing Web2Native installation with Python 3.12, Inno Setup 6 and:
```powershell
python -m pip install -r windows_packaging/requirements-build.txt
.\windows_packaging\build-windows.ps1
```
The script generates the product icon, builds and launches both the portable and installed program in an offline self-test, tests selected shortcuts, and uninstalls the temporary test instance. It then compiles the lightweight web installer with the exact offline installer SHA-256 pinned after any owner signing. The owner must test a live download from the matching public release before distributing the web installer. Outputs are in dist/release. Never distribute a failed or incomplete build.
