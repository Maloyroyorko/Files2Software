"""Attach license notices, create portable ZIP, and create SHA-256 release manifest."""
from pathlib import Path
import hashlib
import base64
import importlib.metadata as md
import json
import os
import shutil
import sys
import re
import zipfile
from desktop.version import VERSION

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
APP = DIST / "Web2Native"
RELEASE = DIST / "release"

def native_inventory(entries, distributions):
    """Match bundled native bytes against wheel RECORD digests; never infer legal clearance."""
    origins = {}
    for dist in distributions:
        name = dist.metadata.get("Name", "")
        if not name:
            continue
        for item in dist.files or []:
            record = item.hash
            if record is None or record.mode != "sha256" or item.suffix.lower() not in {".dll", ".pyd", ".exe"}:
                continue
            # Wheel RECORD SHA-256 values are URL-safe base64 without padding.
            origins.setdefault(record.value, []).append({"distribution":name,
                "version":dist.version,"record_path":item.as_posix()})
    result = {}
    for name, item in sorted(entries.items()):
        if Path(name).suffix.lower() not in {".dll", ".pyd", ".exe"}:
            continue
        encoded = base64.urlsafe_b64encode(bytes.fromhex(item["sha256"])).decode("ascii").rstrip("=")
        matches = sorted(origins.get(encoded, []), key=lambda x:(x["distribution"],x["record_path"]))
        result[name] = {"sha256":item["sha256"], "wheel_record_matches":matches,
                        "status":"wheel_digest_match" if matches else "unresolved_origin"}
    return {"schema":1,"scope":"native files only; Python modules inside EXE are not covered",
            "owner_review_required":True,"files":result}

def copy_notices():
    target = APP / "licenses"
    target.mkdir(exist_ok=True)
    for name in ("LICENSE", "README.md", "SECURITY.md"):
        shutil.copy2(ROOT / name, APP / name)
    shutil.copytree(ROOT / "docs", APP / "docs", dirs_exist_ok=True)
    shutil.copy2(ROOT / "docs/windows-install.md", APP / "WINDOWS-INSTALL.md")
    shutil.copy2(ROOT / "docs/third-party.md", target / "THIRD-PARTY.md")
    components = []
    for dist in sorted(md.distributions(), key=lambda d: d.metadata.get("Name", "").lower()):
        name = dist.metadata.get("Name", "")
        if not name:
            continue
        components.append({"name": name, "version": dist.version, "license": dist.metadata.get("License-Expression") or dist.metadata.get("License") or "See upstream license"})
        for item in dist.files or []:
            if any(part.lower() in {"licenses", "license", "licences"} or part.lower().startswith(("license.", "copying", "notice.")) for part in item.parts):
                source = Path(dist.locate_file(item))
                if source.is_file() and source.stat().st_size < 2_000_000:
                    safe = "_".join(part for part in item.parts if part not in {".",".."})
                    destination = target / name.replace("/", "_") / safe
                    destination.parent.mkdir(exist_ok=True)
                    shutil.copy2(source, destination)
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if python_license.is_file():
        shutil.copy2(python_license, target / "Python-LICENSE.txt")
    for component in components:
        folder = target / component["name"].replace("/", "_")
        component["notice_files"] = [p.relative_to(APP).as_posix() for p in sorted(folder.glob("*")) if p.is_file()]
    (target / "build-environment-components.json").write_text(json.dumps(components, indent=2), encoding="utf-8")
    (target / "license-review.json").write_text(json.dumps({
        "scope":"actual Windows build environment; may contain build-only components",
        "python_version":sys.version.split()[0],
        "missing_distribution_notices":[c["name"] for c in components if not c["notice_files"]],
        "owner_review_required":True,
        "review_state":"inventory-generated-not-legal-clearance"
    }, indent=2), encoding="utf-8")
    entries={}
    for file in sorted(APP.rglob("*")):
        if file.is_file():
            with file.open("rb") as stream:
                entries[file.relative_to(APP).as_posix()]={"sha256":hashlib.file_digest(stream,"sha256").hexdigest(),"bytes":file.stat().st_size}
    native_path = target/"native-components.json"
    native_path.write_text(json.dumps(native_inventory(entries, md.distributions()), indent=2), encoding="utf-8")
    with native_path.open("rb") as stream:
        entries[native_path.relative_to(APP).as_posix()] = {"sha256":hashlib.file_digest(stream,"sha256").hexdigest(),"bytes":native_path.stat().st_size}
    (target/"bundle-files.json").write_text(json.dumps(entries, indent=2), encoding="utf-8")

def portable():
    RELEASE.mkdir(exist_ok=True)
    archive = RELEASE / f"Web2Native-Studio-{VERSION}-Portable-x64.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for path in sorted(APP.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(DIST).as_posix())
    return archive

def manifest():
    files = {}
    for path in sorted(RELEASE.iterdir()):
        if path.suffix.lower() in {".zip", ".exe"}:
            with path.open("rb") as stream:
                files[path.name] = {"sha256": hashlib.file_digest(stream, "sha256").hexdigest(), "bytes": path.stat().st_size}
    expected = {f"Web2Native-Studio-{VERSION}-{kind}-x64.{suffix}" for kind,suffix in
                (("Portable","zip"),("Setup","exe"),("WebSetup","exe"))}
    if set(files) != expected:
        raise RuntimeError("Expected exactly portable ZIP, offline setup and web setup")
    (RELEASE / "SHA256SUMS.txt").write_text("".join(f"{v['sha256']}  {n}\n" for n,v in files.items()), encoding="ascii")
    status=os.environ.get("W2N_AUTHENTICODE","not-signed")
    signer=os.environ.get("W2N_SIGNER_THUMBPRINT","")
    if status not in {"not-signed","owner-signed-verified"} or (status=="owner-signed-verified" and not re.fullmatch("[A-F0-9]{40}",signer)) or (status=="not-signed" and signer):
        raise RuntimeError("Invalid signing report")
    (RELEASE / "release-manifest.json").write_text(json.dumps({
        "version":VERSION,"commit":os.environ.get("GITHUB_SHA","local"),
        "status":"release-candidate","authenticode":status,"signer_thumbprint":signer or None,"files":files,
        "official_store_approval":False,"physical_device_acceptance":False,
    },indent=2), encoding="utf-8")

if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        copy_notices(); portable()
    elif sys.argv[1:] == ["manifest"]:
        manifest()
    else:
        raise SystemExit("Choose prepare or manifest")
