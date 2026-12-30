# Security requirements and threat model

Credit: Maloy Roy Orko | Web Security Insights. Release candidate snapshot.

| Asset / threat | Implemented defense | Remaining acceptance |
|---|---|---|
| Unauthorized website wrapping | Expiring HTTPS domain-control proof bound to exact config; no unverified source/build | Owner legal rights and site-specific review |
| Malformed configuration | Strict schema, bounded imports, typed exports and fixed build templates | Independent code review |
| Unsafe verification destinations | Fixed direct HTTPS challenge endpoint, public IP resolution, no redirects, bounded response | Device networking behavior is not a firewall |
| Untrusted WebView content | Exact HTTPS domains, strict TLS, limited permissions, no native JS bridge, Safe Browsing / fraud warning | Real-device WebView redirects, embedded resources and service workers need testing |
| Private web data | Consent-based offline text, bounded snapshots, private storage, backup defaults and local clear control | Validate site-specific storage and account deletion |
| Build input and environment | Fixed process vectors, fresh source directories, dedicated Gradle home and allowlisted subprocess environment | Host tools, dependencies, installation and local account remain trusted |
| Signing credential handling | No saved passwords; transient per-process key tool environment, local owner keys and certificate continuity | Windows ACLs, backup, secure local machine; Apple Keychain owner setup |
| Artifact substitution | APK/AAB signature verification; IPA identity/signature/profile checks; build hashes and candidate evidence | Physical-device tests, intended distribution signing and independently reviewed provenance |
| Noncompliant release | Privacy/deletion links, store-readiness report and stable publication deny gate | Each app's policies, content, owner declarations and submitted store review |
| Screen customization | Strict enum/color/text validation, finite generated geometry, locally normalized logo, plain native text, bounded dismissible overlays | Device accessibility and lifecycle testing |
| Supply chain | Direct dependency versions, fresh generated source; build inventories and checksums | Exact transitive dependency/license audit and release signing |

This is a working threat model, not a completed independent security audit, MASVS certification or absolute security guarantee. The WebView domain policy does not control every network path; trust the websites being wrapped and their scripts and dependencies. A local adversary with the same user privileges can change tools and application data. Do not ship owner keys, tokens or signing passwords.
