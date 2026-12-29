# Web2Native Studio

**Your Website. Your App. Your Signature.**

Designed by **Maloy Roy Orko | Web Security Insights**  
https://www.websecurityinsights.my.id/

## Status
Development 0.2.0 — M04–M09 source implementation.
PySide6 desktop editor, SQLite project storage, HTTPS domain-control challenge,
offline branding preview and owner-gated Android/Kotlin source export.
No signed APK, AAB, IPA or Windows EXE is generated yet.

## Run locally (Python 3.12)
```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python gui.py
```

On Linux without a display, set QT_QPA_PLATFORM=offscreen for tests.
To validate a project JSON without networking, run `python main.py example-project.json`.

### Use the editor
1. Enter the website HTTPS URL, application name, Android and iOS identifiers, and version.
2. Set branding and optionally import a PNG/JPEG icon. Save the project.
3. Create an ownership challenge. Place the exact token at the displayed HTTPS path on
   every configured domain, responding with text/plain, HTTP 200, no redirect.
4. Verify the domains before the 15-minute challenge expires. Any config edit invalidates proof.
5. Export the Android source into a new directory. Build tools and release signing follow in M10–M12.

A domain-control proof is not a legal rights determination. Only package sites you are authorized
to publish. The desktop preview shows branding, not a live website.

See [requirements](docs/requirements.md), [architecture](docs/architecture.md),
[security model](docs/threat-model.md), [M04–M09 evidence](docs/m04-m09.md), and [milestones](docs/milestones.md).

## Distribution and licensing
The repository already contains the CC0 1.0 Universal dedication; see LICENSE. Third-party dependencies retain their own licenses.

Repository: https://github.com/Maloyroyorko/Files2Software
