# M02 — Security requirements and threat model

Assets: website identity, branding, project configuration, signing keys, native binaries, user sessions, build workers and update channel.

| Threat | Required control | Phase 1 status |
|---|---|---|
| Unauthorized website wrapping | Independently verified ownership or documented permission; no release without verification | Build disabled |
| Unsafe config | Strict schema, no unknown fields, bounded parsing, no embedded credentials | Implemented |
| Unsafe network destinations | HTTPS, exact allowed domains, public DNS/routing policy and redirect validation for future network operations | Syntax only; no network access |
| Unsafe template/build input | Escaping per output format, fixed tool arguments, isolated working directories | Planned |
| Secret disclosure | DPAPI/Credential Manager, Keychain, redacted logs, no plaintext export | No secret-bearing fields; vault planned |
| Untrusted web content | Strict domain navigation, mandatory TLS validation, restricted bridges and file access, least permissions | Planned |
| Signing continuity loss | Separate upload/release identity, fingerprint checks, owner-authorized rotations | Planned |
| Supply chain compromise | Verified dependencies and templates, SBOM, signed updates, pinned CI actions | Planned; direct dependency version specified |
| Unsafe remote iOS jobs | Authenticated owner-controlled workers, time/storage limits, per-job isolation and secret cleanup | Planned |
| Noncompliant release | Current policy checklist and human review, no guaranteed store approval | Build disabled |

DNS syntax validation is not ownership, reachability, or network security verification.
No network requests, credential handling or signing are performed in Phase 1.
Threat model is a working document, not a completed audit or MASVS certification.
