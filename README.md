# Web2Native Studio

**Your Website. Your App. Your Signature.**

Designed by **Maloy Roy Orko | Web Security Insights**  
https://www.websecurityinsights.my.id/

## Status
Phase 1 foundation (0.1.0 development). No APK, AAB, IPA, or EXE is generated yet.
The local CLI validates non-secret project configuration; it performs no website requests and grants no ownership verification.

## Run locally (Python 3.12)
```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python main.py example-project.json
```

See [requirements](docs/requirements.md), [architecture](docs/architecture.md),
[security model](docs/threat-model.md), and [milestones](docs/milestones.md).

## Distribution and licensing
The repository already contains the CC0 1.0 Universal dedication; see LICENSE. Third-party dependencies retain their own licenses.

Repository: https://github.com/Maloyroyorko/Files2Software
