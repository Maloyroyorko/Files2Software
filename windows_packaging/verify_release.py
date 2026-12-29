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
    if len(files)!=2 or {Path(name).suffix.lower() for name in files}!={".zip",".exe"}:
        raise ValueError("Expected exactly portable ZIP and setup EXE")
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
    return {"verified":True,"files":len(files),"portable_entries":len(index),"license_owner_review_required":True}

if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python -m windows_packaging.verify_release DIRECTORY")
    print(json.dumps(verify_release(Path(sys.argv[1])),indent=2))
