# Security and store publishing

Credit: Maloy Roy Orko | Web Security Insights. Version 1.0.0-rc.9.

## Security controls
Android explicitly refuses WebView unsafe browsing warnings, file-scheme access escalation and location prompts; the selected document type and current page are rechecked before returning its URI. Backup and device-transfer exclusions are declared. Both platforms provide local browsing-data clearing and owner-configurable privacy and account deletion links. iOS uses protected local snapshot files, fraud-warning support and local/expiring notification token clipboard. Android uses an isolated Gradle user-home directory, rejects custom startup configuration in it and uses a minimal allowlisted child-process environment rather than passing unrelated account credentials or inherited project/environment overrides. Xcode uses the same host environment allowlist. Corporate proxy or special build environments are not automatically inherited. The tool is not an OS sandbox: install and trust the selected JDK/SDK/Gradle/Xcode, their distribution startup files, host OS and dependencies. No imported build scripts are executed. Android signing registry binds package, fingerprint and maximum signed build number; passwords are transient and redacted, with no promise of memory erasure; OS accounts and ACLs remain essential. iOS private keys remain in the owner's Keychain. No credentials are shipped in fixtures or releases. APK package, version and target API are inspected from the built APK using aapt2. CI actions are pinned to reviewed run-resolved commit SHAs; transitive dependency review remains a release gate.

## Store-readiness checks
Both source exporters contain a store-readiness report with actual local checks and unresolved owner obligations. The desktop can export the same report. The generated native UI opens configured policy/deletion links only on verified domains. iOS includes a privacy manifest for app-native UserDefaults usage (CA92.1); the manifest describes the native shell, not a verified description of the website, SDKs or owner backend. Android targets API 36. The generator uses Xcode/SDK 26 or later and targets Android API 36. Review the latest policies before publishing because deadlines and exceptions change.

- https://developer.apple.com/app-store/review/guidelines/
- https://developer.apple.com/support/upcoming-requirements/
- https://support.google.com/googleplay/android-developer/answer/11926878
- https://support.google.com/googleplay/android-developer/answer/10144311
- https://support.google.com/googleplay/android-developer/answer/13327111

A wrapper with bookmarks/navigation alone can still be rejected for inadequate value or repetitive submissions; no automated check proves the generated app meets store policies. App-specific website behavior, account deletion, privacy, payments, age rating, content and legal rights require an owner review. Store approval is never inferred.

## Automated verification
CI covers Python tests, Qt GUI tests, real synthetic Android signing and verification, iOS simulator and unsigned device archive builds, Swift navigation policy tests, and Windows packaging/installed GUI smoke tests. New defensive tests cover report data minimization, platform policy URL constraints, privacy manifests, inherited build override filtering, signing continuity and artifact-bound device evidence failure. Static and synthetic tests are not an independent security audit.

## Device acceptance
Physical Android and iOS testing has not been performed. See [matrix](device-test-matrix.md) for real acceptance and evidence requirements. No signed Apple IPA is claimed by hosted CI.

## Windows packaging
A PyInstaller onedir application and per-user Inno Setup installer workflow produce unsigned Windows x64 candidate packages and SHA-256 manifests. The workflow launches portable and installed GUI self-tests then uninstalls the test installation. See [Windows installation](windows-install.md) and [third-party notices](third-party.md). GitHub Actions artifact retention is limited, not a permanent GitHub Release.

## Distribution readiness
The candidate is not a stable v1.0.0 release. Stable publication is fail-closed until real-device evidence, owner review, exact license/dependency review and intended distribution signing are completed. Build reports do not certify legal rights, absolute security, store acceptance or the authenticity of manually recorded test evidence. No automatic store publishing is enabled.


## Dependency advisory review

The earlier desktop builds pinned PySide6 6.8.3. Qt's published advisories identify security issues in that version, including issues fixed in 6.8.4 and later. RC6 pins the verified publicly listed PySide6 6.12.1 release and updates PyInstaller to 6.22.3. This reduces exposure to earlier Qt issues; it is not a vulnerability-free certification. Qt advisory CVE-2026-124650 still identifies a color-font loading issue affecting Qt 6.12.1, with Qt 6.12.2 identified as a fixed version; a publicly available matching PySide6 6.12.2 wheel could not be confirmed. The editor does not accept custom font uploads. Treat this as an unresolved upstream dependency review item until a patched public wheel or independently verified patched distribution is available. No exploitability claim is made about this application.

Sources: https://www.qt.io/security-advisories, https://www.qt.io/blog/security-advisory-cve-2026-124650-qt, https://www.qt.io/blog/security-advisory-qtextmarkdownimporter-hbo, https://pypi.org/project/PySide6/6.12.1/.

RC7 records the Windows build environment's exact installed package versions and runs pip-audit on them in a separate environment. A passing Python audit does not rule out native-library vulnerabilities; the Qt advisory remains an explicit stable-release blocker.

Dependency consistency and regression tests are not a comprehensive software composition audit. Review the full installed dependency graph and bundle before stable distribution.

## RC7 audit findings and RC8 changes

The Windows RC7 audit of 26 installed packages found CVE-2026-137940 in Pillow 13.0.0; no fixed version was returned by the audit. The application accepts PNG and JPEG icons only, and neither icon normalization nor iOS icon generation uses ImageMath. Regression tests explicitly reject other formats. This limits exposure to the affected operation but does not patch Pillow. The currently listed public Pillow and PySide6 versions do not resolve the two upstream advisories; retain the fail-closed release gate until verified patched dependencies and tests are available.

Audit evidence: https://github.com/Maloyroyorko/Files2Software/actions/runs/52734977531/artifacts/18234711656

RC8 narrows Qt to the Essentials wheel, isolates the actual Windows build environment, and records a native file provenance inventory. These are footprint and review improvements, not a fix for the Qt GUI advisory.

The RC9 web installer uses only the version-specific GitHub release asset URL and the offline EXE SHA-256 embedded at build time. HTTPS and the checksum are checked before launch. Both installers require owner Authenticode signing for trusted production distribution; a live public release download test remains necessary.
