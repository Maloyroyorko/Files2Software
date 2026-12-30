# Web2Native Studio

[![Download Windows RC9](https://img.shields.io/badge/Download-Windows%20Installer%20RC9-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Maloyroyorko/Files2Software/actions/runs/52740214849/artifacts/18235419310)

**Windows x64 • Release candidate • Use offline Setup EXE until the matching public release is published.**

**Turn your website into your own mobile app.**

A Windows-first desktop builder for creating native Android and iOS WebView applications from an authorized HTTPS website. Configure branding, app identifiers, native features and signing on your own machine—without manually writing the mobile shell.

**Developed by [Maloy Roy Orko](https://github.com/Maloyroyorko) | [Web Security Insights](https://www.websecurityinsights.my.id/)**

[![Windows](https://img.shields.io/badge/Windows-x64-111111)](docs/windows-install.md)
[![Android](https://img.shields.io/badge/Android-APK%20%7C%20AAB-111111)](docs/android-build.md)
[![iOS](https://img.shields.io/badge/iOS-Xcode%20%7C%20IPA-111111)](docs/ios-build.md)
[![License: CC0 1.0](https://img.shields.io/badge/License-CC0%201.0-111111)](LICENSE)
[![GitHub Actions](https://github.com/Maloyroyorko/Files2Software/actions/workflows/ci.yml/badge.svg)](https://github.com/Maloyroyorko/Files2Software/actions)

[Download](#download) · [Quick start](#quick-start) · [Features](#features) · [Architecture](#architecture) · [User manual](docs/user-manual.md) · [Security](#security-and-distribution)

## Download

**[Download Windows installers — RC9](https://github.com/Maloyroyorko/Files2Software/actions/runs/52740214849/artifacts/18235419310)**

The Windows candidate artifact includes the lightweight WebSetup EXE, offline Setup EXE and portable ZIP. The WebSetup EXE downloads its matching offline installer from a published GitHub Release; for an unpublished candidate, use the offline Setup EXE instead. [Installer source](windows_packaging/Web2Native-Web.iss) · [Installation manual](docs/windows-install.md)

| Package | How to obtain it |
| --- | --- |
| Lightweight web installer | [GitHub Releases](https://github.com/Maloyroyorko/Files2Software/releases) (available when its matching release is published) |
| Windows setup EXE | [Download RC9 Windows candidate](https://github.com/Maloyroyorko/Files2Software/actions/runs/52740214849/artifacts/18235419310) |
| Portable Windows ZIP | Included in the same package |
| Source code | [Repository](https://github.com/Maloyroyorko/Files2Software) |
| New builds | [GitHub Actions](https://github.com/Maloyroyorko/Files2Software/actions) |

The linked Windows candidate is **1.0.0-rc.9**, with the screen designer and branded installers. Actions artifacts may expire and require a GitHub login. The package includes a SHA-256 manifest; verify the downloaded files before use. It is unsigned; do not bypass operating-system security warnings.

The source is now RC9, with a branded online installer and optional desktop/Start menu shortcuts. Candidates are for controlled testing only; unresolved dependency advisories remain release blockers. Stable publication remains gated on release verification.

No Python installation is required to run the packaged desktop editor. Mobile compilation still requires platform-specific tools.

## Features

| Area | Capabilities |
| --- | --- |
| Project editor | Local project storage, import, duplication, URL and identity validation |
| Branding | App name, icon, accent color, dark native chrome, opening/loading/farewell screen designer and 15 animation styles |
| Android | Kotlin/WebView source, debug APK, owner-signed release APK and AAB, certificate inspection and signing continuity |
| iOS | Swift/UIKit/WKWebView Xcode project, non-secret Mac handoff, simulator build, owner-signed archive and IPA with eligible provisioning |
| Native UX | Back, Home, Refresh, native menu, accessibility labels, sharing, bookmarks and explicit offline text snapshots |
| Optional features | Verified deep links, Firebase Cloud Messaging, APNs, native document export and supported file handling |
| Security | Expiring domain proof, HTTPS and navigation restrictions, scoped build environments, private signing material kept local |
| Publishing preparation | Privacy and account-deletion links, store-readiness reports, artifact checksums and release evidence |

## Requirements

| Task | Requirements |
| --- | --- |
| Desktop editor | Windows x64 package, or Python 3.12 and dependencies for source use |
| Android compilation | JDK 17, Gradle 8.11.1, Android command-line tools, API 36 and build-tools 36.0.0 |
| iOS source export | Windows or macOS |
| iOS compilation | Owner-controlled Mac with Xcode 26+ and matching SDKs |
| iOS distribution signing | Apple Developer team, valid distribution identity and provisioning |
| Website | Public HTTPS website under your control, with valid TLS and access to publish a verification file |

## Quick start

1. **Install:** Use the WebSetup EXE from a published matching release, or extract the downloaded Actions artifact and run the offline Setup EXE. Choose any writable local installation folder (including another drive), select shortcuts, and optionally launch the application. For portable use, extract the Portable ZIP and run `Web2Native/Web2Native.exe`.
2. **Configure:** Open **New project**; enter an application name, HTTPS website URL, Android package, iOS bundle, version and build number.
3. **Customize:** Import your icon, select colors and native features, customize opening/loading/farewell screens with 15 animation styles and save the project.
4. **Verify:** Choose **Create ownership challenge**. Publish the displayed token at each configured domain's `/.well-known/web2native-verification.txt` endpoint. Select **Verify domains** within 15 minutes.
5. **Build:** Open the Android or iOS build and signing manager, configure your tools and choose the output type.
6. **Test:** Check the generated report, verify output hashes, install on your authorized test devices, and review the appropriate store requirements before distribution.

### Android

Use **Android build & signing manager** to select the JDK, Gradle launcher and SDK. Install the required SDK packages and check the tools. Choose **Build debug APK** for testing or use an owner-controlled PKCS12/JKS keystore and **Build signed APK + AAB** for distribution preparation.

### iOS

Use **iOS build & signing manager** to export an Xcode project and non-secret handoff. Transfer it securely to your Mac, reverify domain control, then build in simulator or distribution mode using the Mac runner. Windows does not compile or sign an iOS IPA by itself.

For the full workflow, including example settings, signing, output verification and troubleshooting, see the [user manual](docs/user-manual.md).

## Architecture

```mermaid
flowchart LR
    U[Desktop editor] --> P[Project and branding]
    P --> V[HTTPS domain verification]
    V --> T[Native template generator]
    T --> A[Android local toolchain]
    T --> M[Owner Mac and Xcode]
    A --> S[Local Android signing]
    M --> I[Apple signing via Keychain]
    S --> O[APK / AAB]
    I --> J[Archive / IPA]
    O --> R[Artifact validation]
    J --> R
```

The desktop application uses Python, PySide6 and SQLite. The native shells use Kotlin/Android WebView and Swift/WKWebView. Signing and build jobs run locally; no hosted signing service or automatic store upload is provided.

See [system architecture](docs/architecture.md) for data flow and trust boundaries.

## Run from source

```powershell
git clone https://github.com/Maloyroyorko/Files2Software.git
cd Files2Software
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe gui.py
```

To run tests or validate the example configuration:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe main.py example-project.json
```

On Linux or macOS, activate the Python environment using `.venv/bin/activate`; on headless systems set `QT_QPA_PLATFORM=offscreen` for GUI tests. See [Windows packaging](docs/windows-install.md) to build the EXE and installer.

## Documentation

| Guide | Contents |
| --- | --- |
| [User manual](docs/user-manual.md) | End-to-end workflow and troubleshooting |
| [Windows installation](docs/windows-install.md) | Setup, portable use and packaging |
| [Android build and signing](docs/android-build.md) | Toolchain, APK/AAB and keystore security |
| [iOS build and signing](docs/ios-build.md) | Xcode, Mac handoff and provisioning |
| [Native features](docs/native-features.md) | Push, deep links, files, bookmarks |
| [Screen designer](docs/branding-screens.md) | Opening/loading/farewell, social handles and 15 animated presets |
| [Security and publishing](docs/security-and-publishing.md) | Security controls and store preparation |
| [Device acceptance](docs/device-test-matrix.md) | Physical-device verification |
| [Release checklist](docs/remaining-release.md) | Signing, verification and publication |
| [Third-party notices](docs/third-party.md) | Dependency licensing |
| [Security policy](SECURITY.md) | Responsible reporting |

## Security and distribution

Web2Native Studio is for websites you own or are authorized to package. Domain control is not a legal rights determination. Signing keys and passwords are not stored in project configuration; preserve your signing-key backups.

Desktop tests and Windows installation have passed for RC6. Android APK/AAB compilation and the farewell-screen emulator check passed for RC5; see [CI results](https://github.com/Maloyroyorko/Files2Software/actions) for current mobile runtime status. Physical-device acceptance, production signing, license review and per-app store review are separate. Neither the generator nor a successful build guarantees store approval or complete website compatibility.

See [security model](docs/threat-model.md) and [release checklist](docs/remaining-release.md) before distributing an application.

## License and credits

Project source is dedicated under [CC0 1.0 Universal](LICENSE). Third-party libraries and tools retain their respective licenses; see the [notices](docs/third-party.md).

**Maloy Roy Orko | Web Security Insights**

[GitHub](https://github.com/Maloyroyorko) · [Website](https://www.websecurityinsights.my.id/) · [LinkedIn](https://www.linkedin.com/in/maloyroyorko/)
