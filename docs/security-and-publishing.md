# Security and store publishing

Credit: Maloy Roy Orko | Web Security Insights. Version 1.0.0-rc.5.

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
