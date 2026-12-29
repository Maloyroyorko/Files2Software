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

Current implementation: Windows editor, schema and CLI, SQLite, domain-control challenge, and Android source template renderer. The binary build/release gate remains disabled. Other build, signing, and release components are planned.

## Boundaries
UI never invokes arbitrary shell commands. Validated project configuration contains no secret material.
Future workers accept typed requests only, use fixed tool invocations, isolated workspaces and limits.
Secrets stay in platform credential stores with narrowly scoped access; ownership proofs are kept separately from editable JSON.
The renderer uses immutable template versions and context-appropriate encoding.
Android output: APK/AAB and source. iOS output: source, archive, IPA where provisioning permits; macOS runner required.
Release reports distinguish automated evidence from human checks. Policy data is versioned and refreshed before release.

## Lifecycle
Draft -> validated config -> ownership verified -> configured -> generated -> compiled -> signed -> verified -> reviewed -> exported.
A failure never silently downgrades security or advances a project.
Future persistence uses SQLite and transactional migrations. Project schema version 1 is implemented.
