# iOS build and signing
Credit: Maloy Roy Orko | Web Security Insights.

## Native project
Native, dependency-free Swift/UIKit Xcode project. Configured reverse-DNS bundle ID, app name, version and build, opaque 1024px app icon, accent and dark native chrome. Generated project uses a checked-in Xcode project template and separate data files; website content never becomes executable build settings. Supports current Xcode 26+ and iOS 15+ deployment target.

## WebView and navigation
WKWebView with HTTPS-only exact-host navigation and response checks, up to 10 independently verified App-Bound Domains, default ATS/TLS trust, no native JavaScript bridge, disabled new windows and inspection, and denied camera/microphone requests. Native Back/Home/Refresh and status feedback are included. Third-party resource behavior depends on WKWebView; these controls are not a general network firewall. Site compatibility, permissions, authentication and device behavior require additional testing.

## Mac handoff
Windows exports source and a non-secret handoff containing configuration, branding and normalized icon only. A user-controlled Mac with Python dependencies and Xcode 26+ runs `python -m engines.ios.mac_runner HANDOFF OUTPUT` and prompts for fresh domain-control verification. The Mac GUI can build directly from a current verified project. The runner regenerates trusted source; it does not execute a transferred arbitrary Xcode project or use an untrusted remote command. Transfer over an owner-approved channel (e.g. authenticated file sharing); there is no automatic SSH/cloud provisioning or hosted signing service. User must control the Mac. Simulator compilation is explicitly unsigned and not installable on a physical iPhone.

## Distribution signing
Owner-configured Xcode automatic signing or explicit manual team, profile and certificate selector. Uses installed Mac Keychain signing identity; the application never imports private certificates or Apple account credentials. Xcode archives for generic iOS and exports App Store Connect IPA; runner validates output identity, platform, version, signature/team, distribution entitlements and provisioning profile before publishing archive/IPA with hashes. No upload, key rotation or account management. Signing must be separately tested with an eligible Apple Developer team and authorized profile; synthetic CI cannot establish valid distribution signing or store approval.

## Verification
Python tests cover generator, handoff, security gates, mocked orchestration and signing options. Native CI builds a synthetic unsigned iOS simulator application and unsigned device archive, plus compiles and runs the Swift navigation-policy fixtures. No real signing secrets or iOS distribution files are added to the repository.
