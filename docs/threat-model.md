# M02 — Security requirements and threat model

Assets: website identity, branding, project configuration, signing keys, native binaries, user sessions, build workers and update channel.

| Threat | Required control | Phase 1 status |
|---|---|---|
| Unauthorized website wrapping | Independently verified ownership or documented permission; no release without verification | Source export gated by domain control; binary build disabled |
| Unsafe config | Strict schema, no unknown fields, bounded parsing, no embedded credentials | Implemented |
| Unsafe network destinations | HTTPS, exact allowed domains, public DNS/routing policy and redirect validation for future network operations | Fixed HTTPS endpoint; public-address resolution and TLS validation; synthetic tests only |
| Unsafe template/build input | Escaping per output format, fixed tool arguments, isolated working directories | Source template generation with typed values and encoded resources; build isolation planned |
| Secret disclosure | DPAPI/Credential Manager, Keychain, redacted logs, no plaintext export | No secret-bearing fields; vault planned |
| Untrusted web content | Strict domain navigation, mandatory TLS validation, restricted bridges and file access, least permissions | Planned |
| Signing continuity loss | Separate upload/release identity, fingerprint checks, owner-authorized rotations | Planned |
| Supply chain compromise | Verified dependencies and templates, SBOM, signed updates, pinned CI actions | Planned; direct dependency version specified |
| Unsafe remote iOS jobs | Owner-controlled Mac handoff with fresh domain proof; regenerate bundled sources, fixed Xcode invocations and timeouts; no private key transfer | Implemented local runner and manual handoff; automatic remote transport not implemented |
| Noncompliant release | Current policy checklist and human review, no guaranteed store approval | Build disabled |

DNS syntax validation is not ownership or reachability verification. The optional verification flow checks public DNS addresses, validates TLS and reads only a bounded fixed challenge path without redirects or proxy use. Ownership proof is session-local and expires. WebView navigation and subresource restrictions are not a network firewall; WebView redirect behavior, service workers and device behavior still need testing. The tool does not perform credential handling or release signing.
Threat model is a working document, not a completed audit or MASVS certification.
