# Web2Native Studio

**Your Website. Your App. Your Signature.**

Designed by **Maloy Roy Orko | Web Security Insights**  
https://www.websecurityinsights.my.id/

## Status
**1.0.0-rc.4 — release candidate.** Native security hardening, store-readiness reports, test and Windows packaging workflows. Stable acceptance requires real-device and owner release evidence.
PySide6 desktop editor, SQLite project storage, HTTPS domain-control challenge,
offline branding preview and owner-gated Android/Kotlin source export.
The Android Build & Signing Manager generates debug APKs and owner-signed release APK/AAB pairs using a configured toolchain. The iOS Build & Signing Manager exports a native Xcode project and a non-secret handoff; a trusted Mac with Xcode 26+ builds an unsigned simulator app or owner-signed archive and IPA. Windows EXE packaging builds a portable application directory and per-user installer in GitHub Actions. These are unsigned release-candidate packages, not a stable release.

## Windows EXE and installer
Download the **windows-release-candidate** artifact from a passing [GitHub Actions workflow](https://github.com/Maloyroyorko/Files2Software/actions), then verify SHA-256. See [Windows installation and build instructions](docs/windows-install.md). No Python installation is needed for the packaged editor.

## Run locally (Python 3.12)
```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python gui.py
```

On Linux without a display, set QT_QPA_PLATFORM=offscreen for tests.
To validate a project JSON without networking, run `python main.py example-project.json`.

### Use the editor
1. Enter the website HTTPS URL, application name, Android and iOS identifiers, and version.
2. Set branding, optionally import a PNG/JPEG icon and configure **Native features and notifications**. Save the project. The native feature settings include optional verified privacy and account deletion URLs. Export a **store-readiness report** before preparing a submission.
3. Create an ownership challenge. Place the exact token at the displayed HTTPS path on
   every configured domain, responding with text/plain, HTTP 200, no redirect.
4. Verify the domains before the 15-minute challenge expires. Any config edit invalidates proof.
5. Export Android source, or open **Android build & signing manager**.
6. Install trusted JDK 17, Gradle 8.11.1 and Android command-line tools; configure their local paths. Accept SDK terms as appropriate in the official tools, then use Install SDK packages and Check tools.
7. Create an owner PKCS12 keystore (or select an existing PKCS12/JKS), inspect its certificate, and securely back up the key. Re-enter passwords for signing.
8. Select debug APK or signed release APK + AAB, choose a new output folder, and read the verified artifact report. Always test a generated app before distribution.

### iOS on Windows or macOS
1. Verify every configured website domain; iOS supports up to 10 App-Bound Domains.
2. Open **iOS build & signing manager** and export the Xcode project plus handoff.
3. Transfer the non-secret `handoff.json` to an owner-controlled Mac with this repository and Python dependencies installed. Reverify the domains interactively:
```sh
python -m engines.ios.mac_runner /path/to/handoff.json /path/to/simulator-output
```
4. For an App Store distribution export, configure the owner's certificates, Apple Developer Team and profiles in Xcode and the Mac Keychain. On the Mac, select the distribution mode in the GUI or use:
```sh
python -m engines.ios.mac_runner /path/to/handoff.json /path/to/release-output --mode distribution --team ABCDEFGHIJ
```
For manual signing, add `--style manual --profile "Installed profile"`. A signing identity can be selected by certificate SHA-1 fingerprint using `--certificate`. No credentials or profiles are imported into the Windows application. Simulator output is not a device-installable IPA; signed release export is dependent on the owner's Apple setup. No publishing is automated.

See [native features and owner setup](docs/m17-m20.md) for push, domain association files, document export and offline bookmarks. Push provider setup and device testing are required.

A domain-control proof is not a legal rights determination. Only package sites you are authorized
to publish. The desktop preview shows branding, not a live website.

See [M21–M30 security and release scope](docs/m21-m30.md), [physical-device matrix](docs/device-test-matrix.md), [requirements](docs/requirements.md), [architecture](docs/architecture.md),
[security model](docs/threat-model.md), [M04–M09 evidence](docs/m04-m09.md), and [M10–M12](docs/m10-m12.md), [M13–M16](docs/m13-m16.md), and [milestones](docs/milestones.md).

## Distribution and licensing
The repository already contains the CC0 1.0 Universal dedication; see LICENSE. Third-party dependencies retain their own licenses.

Repository: https://github.com/Maloyroyorko/Files2Software

### Remaining distribution acceptance
See [owner signing, device verification and release gates](docs/remaining-release.md). Hosted CI virtual-device smoke tests are not physical-device or store approval.
