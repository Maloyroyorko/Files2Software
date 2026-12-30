"""Verify candidate package bytes, archive inventory and notices. Not a signature verifier or legal certification."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

def digest_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def verify_release(root: Path):
    report=json.loads((root/"release-manifest.json").read_text(encoding="utf-8"))
    if report["status"]!="release-candidate" or report["official_store_approval"] or report["physical_device_acceptance"]:
        raise ValueError("Expected candidate, not a claim of release acceptance")
    files=report["files"]
    version=report.get("version")
    if version in (None,"1.0.0-rc.7","1.0.0-rc.8"):
        if len(files)!=2 or {Path(name).suffix.lower() for name in files}!={".zip",".exe"}:
            raise ValueError("Expected exactly portable ZIP and setup EXE")
    else:
        expected={f"Web2Native-Studio-{version}-{kind}-x64.{suffix}" for kind,suffix in
                  (("Portable","zip"),("Setup","exe"),("WebSetup","exe"))}
        if set(files)!=expected:
            raise ValueError("Expected portable ZIP, offline setup and web setup")
    for name, item in files.items():
        if Path(name).name!=name or "/" in name or "\\" in name:
            raise ValueError("Invalid candidate filename")
        path=root/name
        if not path.is_file() or path.stat().st_size!=item["bytes"] or digest_file(path)!=item["sha256"]:
            raise ValueError("Candidate artifact hash mismatch: "+name)
    expected_sums={f"{item['sha256']}  {name}" for name,item in files.items()}
    if set((root/"SHA256SUMS.txt").read_text(encoding="ascii").splitlines())!=expected_sums:
        raise ValueError("Checksum list differs from manifest")
    archive=root/next(name for name in files if name.endswith(".zip"))
    prefix="Web2Native/"
    index_name=prefix+"licenses/bundle-files.json"
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=len(set(names)):
            raise ValueError("Duplicate archive names")
        for name in names:
            p=PurePosixPath(name)
            if not name.startswith(prefix) or ".." in p.parts or "\\" in name or p.is_absolute():
                raise ValueError("Unexpected archive path")
        index=json.loads(z.read(index_name))
        if set(names)!={prefix+name for name in index}|{index_name}:
            raise ValueError("Archive differs from file index")
        required={"Web2Native.exe","LICENSE","licenses/THIRD-PARTY.md",
                  "licenses/build-environment-components.json","licenses/license-review.json"}
        if not required.issubset(index):
            raise ValueError("Required program or license inventory missing")
        for name, item in index.items():
            info=z.getinfo(prefix+name)
            if info.file_size!=item["bytes"]:
                raise ValueError("Incorrect included file size")
            with z.open(info) as stream:
                if hashlib.file_digest(stream,"sha256").hexdigest()!=item["sha256"]:
                    raise ValueError("Incorrect included file hash")
        review=json.loads(z.read(prefix+"licenses/license-review.json"))
        if review["owner_review_required"] is not True:
            raise ValueError("License review cannot be automatically approved")
        # RC8+ records the complete native-file inventory. Older RC7 packages are
        # readable for historical review but must not claim this additional evidence.
        native_name="licenses/native-components.json"
        if native_name in index:
            native=json.loads(z.read(prefix+native_name))
            expected={name for name in index if Path(name).suffix.lower() in {".dll",".pyd",".exe"}}
            if native.get("schema")!=1 or native.get("owner_review_required") is not True or set(native.get("files",{}))!=expected:
                raise ValueError("Incomplete native component inventory")
            for name,item in native["files"].items():
                matches=item.get("wheel_record_matches")
                if item.get("sha256")!=index[name]["sha256"] or not isinstance(matches,list) or item.get("status")!=("wheel_digest_match" if matches else "unresolved_origin"):
                    raise ValueError("Invalid native component evidence")
        elif report.get("version") not in (None,"1.0.0-rc.7"):
            raise ValueError("Missing native component inventory")
    return {"verified":True,"files":len(files),"portable_entries":len(index),"license_owner_review_required":True}

if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python -m windows_packaging.verify_release DIRECTORY")
    print(json.dumps(verify_release(Path(sys.argv[1])),indent=2))
