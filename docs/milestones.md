# Roadmap

| ID | Milestone | State |
|---|---|---|
| M00 | Requirements and licensing | Requirements documented; existing CC0 1.0 retained |
| M01 | Architecture and schema | Foundation implemented |
| M02 | Threat model and security requirements | Baseline documented; config controls implemented |
| M03 | Repository and CI initialization | Local repository and workflow prepared; hosted CI executed; see Actions |
| M04 | Windows GUI | Implemented; Windows and Ubuntu offscreen CI tests passed |
| M05 | Project management and database | Implemented; local CRUD and conflict tests passed |
| M06 | Website verification and compatibility | Implemented HTTPS domain-control and URL preflight; synthetic tests passed; live site proof and rendering checks pending |
| M07 | Branding editor and mobile preview | Implemented; offline preview and bounded icon normalization |
| M08 | Native Android template | Implemented; exported fixture compiled successfully in hosted Android CI |
| M09 | Android WebView | Implemented; static checks and debug compilation passed; emulator/device verification pending |
| M10 | Dependency setup | Implemented discovery, validation and fixed SDK package installation; hosted toolchain passed; JDK/Gradle bootstrap guided |
| M11 | APK/AAB engine | Implemented debug APK and signed release APK/AAB pipeline; hosted signed APK/AAB and debug APK verification passed |
| M12 | Android signing | Implemented owner PKCS12 creation, JKS/PKCS12 import, certificate continuity, signing and verification; hosted signed APK/AAB and debug APK verification passed |
| M13 | Native iOS template | Implemented; hosted simulator and device archive compilation passed |
| M14 | WKWebView | Implemented; Swift navigation fixtures and native compile passed; device navigation pending |
| M15 | macOS build integration | Implemented Mac GUI/CLI runner and non-secret handoff; hosted simulator and unsigned device archive passed |
| M16 | iOS signing and archive | Implemented owner-controlled archive/export with signature/provisioning checks; unsigned archive passed and signing flow unit-tested; actual signed IPA requires owner Apple credentials |
| M17 | Navigation/accessibility | Implemented native controls and accessibility; real assistive-technology testing pending |
| M18 | Notifications/deep links | Implemented opt-in FCM/APNs and verified link routing; provider setup and device delivery testing pending |
| M19 | File management/sharing | Implemented native link sharing, document selection/export and bounded public downloads; device tests pending |
| M20 | Offline content/bookmarks | Implemented explicit bounded text snapshots and bookmarks; device tests pending |
| M21 | Mobile hardening | Implemented mobile access restrictions, file-selection binding, native privacy controls and backup restrictions; device validation pending |
| M22 | Desktop/build security | Implemented build environment isolation and override filtering; dependency audit and trusted tool installation remain owner responsibilities |
| M23 | Credential and signing security | Implemented signing build-number continuity and credential handling improvements; owner credentials required for Apple signing |
| M24 | App Store compliance | Implemented privacy manifest, native privacy links and Apple preflight; per-app review pending |
| M25 | Google Play compliance | Implemented API 36 preflight, native privacy/deletion links, and Play checklist; per-app review pending |
| M26 | Unit/integration tests | Implemented release-candidate regression tests and cross-platform build workflow; see CI |
| M27 | Security regression | Implemented defensive regression tests, fail-closed release checks; no independent penetration-test certification |
| M28 | Real-device E2E | Acceptance matrix, artifact-bound evidence helper and CI virtual-device launch smoke implemented (RC2 startup failed; RC3 Android diagnosed missing AVD; RC4 isolated AVD recovery pending verification); actual physical-device execution blocked pending owner devices and signed test artifacts |
| M29 | EXE/installer/docs | Portable Windows EXE and per-user installer, hosted install smoke passed for RC1; RC2 adds package inventory verification and optional owner signing |
| M30 | Release 1.0.0 | 1.0.0-rc.4 candidate prepared; draft prerelease gated by CI, stable publication gated on physical-device, license and owner approval |
