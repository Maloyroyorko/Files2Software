# Web2Native Studio — User manual

Developed by **Maloy Roy Orko | [Web Security Insights](https://www.websecurityinsights.my.id/)**.

## 1. Install the desktop application

Download the Windows artifact from the [repository Actions page](https://github.com/Maloyroyorko/Files2Software/actions). Extract the outer artifact ZIP, verify the setup EXE and portable ZIP against `SHA256SUMS.txt`, then choose one:

- **Installer:** run the verified setup executable and follow the per-user installation wizard.
- **Portable:** extract the entire portable ZIP into a writable folder and launch `Web2Native/Web2Native.exe`. Keep the executable and its accompanying files together.

The hosted package is unsigned; do not override system security warnings. If you prefer, build the editor from trusted source. See [Windows installation](windows-install.md).

## 2. Create an application

Select **New project**. Complete **Application configuration** using your actual site and identifiers; the following are illustrative:

| Field | Example | Purpose |
| --- | --- | --- |
| Application name | My Website | Visible native application name |
| Website HTTPS URL | `https://example.com/` | Initial page |
| Android package | `com.example.myapp` | Android application ID; keep it on updates |
| iOS bundle | `com.example.myapp` | iOS bundle ID; keep it on updates |
| Version | `1.0.0` | User-visible version |
| Build number | `1` | Increment on updates |
| Verified domains | `example.com,www.example.com` | Exact allowed hosts; include the initial host |

Use public ASCII DNS hostnames and an HTTPS URL without credentials, query, fragment or nonstandard port. Subdomains and the apex host are distinct. iOS supports up to ten App-Bound Domains.

Use **Import configuration**, **Duplicate project** and **Delete project** as needed. Each project is stored locally. Importing or duplicating configuration does not carry ownership approval or signing keys.

## 3. Brand the shell

In **Branding**, set the accent, splash message, dark native chrome and optional PNG/JPEG icon. Choose supported options in **Native features and notifications**, including policy and account deletion URLs where appropriate. Use **Save project**.

Open **Loading & farewell screen designer** to set opening, loading and farewell styles, colors, messages, social handles and optional package/version display. Select from fifteen animations and preview the Android or iOS identity; see [Screen designer](branding-screens.md).

The preview is offline and illustrates the native shell. It does not render or test your website.

## 4. Verify website control

1. Click **Create ownership challenge** after saving final settings.
2. On each listed domain, serve the displayed token at the exact path `/.well-known/web2native-verification.txt`.
3. Ensure the endpoint returns HTTP 200 directly over HTTPS with content type `text/plain` and the matching token as its body. Redirects, non-public DNS addresses and TLS errors are rejected.
4. Click **Verify domains** within 15 minutes. Reverify after a configuration edit or expiry.
5. Remove the verification file when no longer needed.

The verification is not a legal authorization audit. Only package websites you are authorized to publish.

## 5. Build Android

### Set up trusted tools

Install a trusted JDK 17, Gradle 8.11.1 and the Android SDK command-line tools. In **Android build & signing manager**, select the JDK directory, Gradle launcher (on Windows, the Gradle batch launcher) and Android SDK root. Accept the appropriate Android SDK license terms using the official tools. Select **Install SDK packages** and **Check tools**. Required packages include platform 36 and build-tools 36.0.0.

### Debug build

Choose **Build debug APK** and select a new output directory. Review the report and test on an authorized Android test device using its normal app installation controls. Debug APKs are not Play Store release packages.

### Signed build

1. Use **Create new PKCS12** to create an owner key, or browse to an existing PKCS12/JKS keystore.
2. Enter the alias and passwords. Store a secure offline backup of the original key. Never upload the keystore or password.
3. Select **Inspect certificate** and confirm the public fingerprint matches your intended application identity.
4. Re-enter the passwords for **Build signed APK + AAB**. Choose a new output directory.
5. Review the returned `build-report.json`, artifact hashes and public signing certificate fingerprint.

The signed APK can be used for appropriate device tests. The AAB is the Play Console upload format. If using Play App Signing, follow Google's upload-key and app-signing key requirements; a local fingerprint does not establish the identity of an existing Play listing.

For users who want to inspect generated source, choose **Export Android source (not APK)** in the main window. See [Android build and signing](android-build.md).

## 6. Build iOS

Windows exports source and a non-secret handoff; compilation and signing require a trusted Mac.

1. Open **iOS build & signing manager** and choose **Export Xcode project + Mac handoff**.
2. Transfer the handoff to your own Mac over an approved file-transfer channel.
3. Install Xcode 26+ with the matching iOS SDK, clone the repository at the same version and install Python dependencies.
4. Run a simulator build from the repository root, using new output paths:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m engines.ios.mac_runner /path/to/handoff.json /path/to/simulator-output
```

The runner presents a new verification challenge. Publish its token on every domain and type `VERIFY` when ready. Simulator output is not a device-installable IPA.

For distribution, set up an eligible Apple Developer team, App ID, distribution signing identity and provisioning profile in Xcode and the Mac Keychain. Use the Mac GUI or the CLI:

```bash
python -m engines.ios.mac_runner /path/to/handoff.json /path/to/release-output --mode distribution --team ABCDEFGHIJ
```

Replace the example team ID. For manual signing, add `--style manual --profile "Installed profile"`. An installed signing certificate can be selected with `--certificate` and its SHA-1 fingerprint. No Apple private credentials are imported into Windows.

Use TestFlight or a suitable owner-signed test build for physical-device testing. See [iOS build and signing](ios-build.md).

## 7. Configure native features

- Native Back, Home, Refresh and More controls are available in generated shells.
- Enable deep links only after publishing platform association documents for the exact app identity and verified host names.
- Configure FCM or APNs using your own provider and backend. Do not enter private server credentials in the editor.
- Enable native file features only when needed. Supported public downloads and documents are bounded; authenticated downloads are not supported.
- Explicit bookmarks and offline text snapshots are not a full offline replica of your site.

See [Native features and notifications](native-features.md) for association file locations, push payload configuration and data handling.

## 8. Check and distribute

Use **Export store-readiness report**. Review the output, the website's actual behavior and its privacy policy, account deletion, accessibility and native functionality. Test the application against the [device acceptance checklist](device-test-matrix.md).

For Android, follow the Google Play Console submission process with the appropriate AAB and upload key. For iOS, use the owner-signed IPA and App Store Connect. Review current platform policies and provide actual app privacy disclosures and listing assets. Publication is manual and approval depends on the actual application.

Verify source, signatures, artifacts and notices using the [release checklist](remaining-release.md). No output is automatically published.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Verification fails | Correct host, exact token/path, valid TLS, direct HTTP 200, text/plain, expiry |
| Build controls unavailable | Save configuration and verify the current domains again |
| Android tools missing | Selected JDK root, Gradle launcher, SDK root, SDK licenses and required packages |
| Wrong release certificate | Inspect the original keystore, alias and certificate; don't replace the key for an existing app |
| Existing output folder | Choose a new path to avoid overwriting artifacts |
| Website appears blank or login breaks | Check HTTPS, exact allowed hosts, redirects and external resources; don't disable TLS or permission controls |
| iOS build unavailable on Windows | Export a handoff and build on an owner-controlled Mac |
| iOS signing fails | Check Xcode version, bundle ID, team, Keychain identity and provisioning profile |
| Windows app won't launch | Verify the package hash and extract all companion files; do not bypass security warnings |

For reproducible defects, use [GitHub Issues](https://github.com/Maloyroyorko/Files2Software/issues). Report security concerns privately per [SECURITY.md](../SECURITY.md); never attach credentials or private user data.
