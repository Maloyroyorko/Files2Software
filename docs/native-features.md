# Native features and notifications

Designed by **Maloy Roy Orko | Web Security Insights**.

Open **Native features and notifications** in the desktop editor, select features, save your project and verify the domains before exporting/building.

- **Navigation and accessibility:** native Back/Home/Refresh/More controls, accessible labels, minimum touch targets, Android scrollable controls and status live region, iOS Dynamic Type and contrast-aware controls. Website accessibility remains the website owner's responsibility.
- **Deep links and push:** optional HTTPS Android App Links and iOS Universal Links, constrained to the ownership-verified hosts on cold and warm launches. Optional Firebase Cloud Messaging (Android) and APNs (iOS) native registration/notification tap handling. Push registration is user-initiated; copy the device registration token explicitly from the native menu. Provider/backend enrollment and real device testing are required.
- **Files and sharing:** system share sheet for a verified page link (query/fragment removed); optional Android single-document file chooser for JPEG/PNG/PDF/plain text, with reported size capped at 10 MiB. The native text export uses Android's Storage Access Framework and Apple's document picker. iOS HTML file inputs use WebKit's OS-managed picker; the desktop Files toggle controls native text export, not WebKit's built-in HTML input. User-confirmed public PDF/PNG/JPEG/plain-text downloads are capped at 10 MiB, use a separate HTTP client without WebView session cookies, reject redirects and export through the OS picker. No authenticated downloads, broad storage permissions or arbitrary filesystem access are provided. Upload behavior requires device verification.
- **Bookmarks and offline text:** explicit bookmarks and plain-text offline snapshots (50 entries total, up to 10 snapshots of 100,000 characters), open online, read offline, export if enabled, delete and clear all. Snapshots contain no active HTML or JavaScript. Page links omit query/fragment; visible page text and paths may still be sensitive. Native storage is app-private; Android backup is disabled and iOS snapshot files are protected and excluded from backup. No automatic page crawling or full offline website replication.

## Owner configuration

### Verified deep links
For each enabled domain, serve HTTPS association documents without redirects:
- Android: `/.well-known/assetlinks.json`, content type application/json. Use a JSON array with relation `delegate_permission/common.handle_all_urls`, target namespace `android_app`, the exact Android application ID and `sha256_cert_fingerprints` containing the SHA-256 fingerprint of the actual distribution signing certificate (Play App Signing certificate if applicable).
- iOS: `/.well-known/apple-app-site-association` (no extension), content type application/json. Set `applinks.details` to a list containing the exact `appID` (Apple Team ID + dot + bundle ID), with `paths` for the URLs you want handled. Enable Associated Domains in the Apple App ID and signing profile.

A domain-control challenge does not replace platform association verification. Restrict server association paths where appropriate.

### Push
Android: register the exact application ID in your Firebase project; enter the public Android application ID, project ID, numeric sender ID and restricted client API key into the desktop feature settings. Use an owner-operated backend with FCM HTTP v1 credentials stored only on the server. This client expects data-only messages containing optional `title`, `body` and `url` strings. Do not send sensitive information or notification payloads that bypass the app's data-only handling. Firebase public client identifiers are embedded only for Android runtime use; never enter a private server credential.

iOS: enable Push Notifications in the Apple developer App ID, create a compatible distribution profile and configure your owner-operated APNs provider. Use standard APNs alert payloads and an optional top-level `url` string. The distribution entitlement is production; use an appropriate development profile/environment for debugging. APNs system alerts are OS-managed. Opt-out unregisters locally; the provider must also remove or disable that token on its server.

Both: no provider secrets, automatic campaigns, tracking, token upload to third-party application servers, or background page execution are implemented. A copied token is sensitive operational data. Test payload delivery, permission denial, foreground/background behavior, invalid URL rejection, token refresh and opt-out on owner-controlled devices before distributing.

## Verification
Run `python -m unittest tests.test_native_features -v` for schema, persistence, default permissions, capability exports and handoff round trips. Hosted CI is configured to compile a baseline Android release and capability-enabled debug fixture, baseline iOS simulator and capability-enabled unsigned device archive. Synthetic settings are not live credentials. Physical device, accessibility and store submission acceptance require separate acceptance.
