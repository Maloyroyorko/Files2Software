# M01 — System architecture

```mermaid
flowchart TD
  UI[Windows PySide6 UI] --> C[Typed project configuration]
  C --> O[Domain ownership verification]
  O --> P[Security and policy gate]
  P --> T[Versioned native template renderer]
  T --> A[Local Android worker]
  T --> I[Owner-controlled macOS worker]
  A --> S[Android owner signing]
  I --> X[Apple owner signing]
  S --> V[Artifact and signature validation]
  X --> V
  V --> R[Release package and human review]
```

Current implementation: desktop editor, schema and CLI, SQLite, domain-control challenge, Android source/build/signing pipeline, iOS source template and Mac GUI/CLI runner. Distribution signing depends on the owner’s Mac provisioning setup. Automatic store publication remains disabled.

## Boundaries
UI never invokes arbitrary shell commands. Validated project configuration contains no secret material.
Local workers accept typed requests only, use fixed tool invocations and isolated workspaces. The cross-platform iOS handoff carries only editable non-secret data; domain ownership is reverified on the Mac.
Android signing passwords are transient and scoped to signing processes; Apple identities stay in the owner’s Mac Keychain. Ownership proofs are kept separately from editable JSON.
The renderer uses immutable template versions and context-appropriate encoding.
Android output: APK/AAB and source. iOS output: source, archive, IPA where provisioning permits; macOS runner required.
Release reports distinguish automated evidence from human checks. Policy data is versioned and refreshed before release.

## Lifecycle
Draft -> validated config -> ownership verified -> configured -> generated -> compiled -> signed -> verified -> reviewed -> exported.
A failure never silently downgrades security or advances a project.
SQLite persistence and project schema version 1 are implemented.
