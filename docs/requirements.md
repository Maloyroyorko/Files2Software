# M00 — Product requirements

Owner credit: Maloy Roy Orko | Web Security Insights

## Product
Windows-first no-code builder for websites the operator owns or has explicit permission to publish. Native Kotlin/Android WebView and Swift/WKWebView templates. Android APK/AAB built locally; iOS source export and customer-controlled macOS compilation. Python/PySide6 desktop app packaged on Windows using PyInstaller and a Windows installer.

## Functional requirements
- Project CRUD, URL and identity validation, version monotonicity, icon and theme editor, mobile preview.
- Independently verified website rights before release. Verification must be bound to actual project domains; importing a project must never confer trust.
- Native navigation, sharing, bookmarks, offline content and optional notifications where justified. Permissions requested only when needed.
- Android local build and owner-managed signing; iOS Xcode project and authenticated, customer-controlled macOS runner.
- Signature verification, checksums, SBOM, release package, privacy and policy checklist.
- No automatic publishing and no claim of guaranteed approval.
- Keep user credentials out of project JSON, source exports and logs.

## Non-functional requirements
Local-first, fail closed, inspectable source export, accessibility, bounded input/output, redacted diagnostics, no telemetry by default, no administrator permissions needed for ordinary operation.

## Acceptance
Phase 1: documented scope and constraints; validated schema; disabled build gate; passing local tests; CI definition; documented remaining gates.
Release: clean Windows build/install, real-device Android and iOS tests, signed artifacts, dependency review, manual privacy and store-policy review, owner approval. iOS needs an eligible Mac and developer identity.

## Licensing
Use the existing repository's CC0 1.0 Universal dedication. Third-party dependencies remain under their respective terms.
