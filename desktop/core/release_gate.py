"""Release evidence preflight. Owner review is not software-generated proof."""
from enum import Enum
from datetime import datetime
from pathlib import Path
import hashlib
import json
import re

class ReleaseStatus(str, Enum):
    FOUNDATION_ONLY = "foundation_only"
    RELEASE_CANDIDATE = "release_candidate"

class BuildUnavailable(RuntimeError):
    pass

DEVICE_CHECKS = (
    "cold_launch", "navigation_tls", "offline_reconnect", "file_picker_export",
    "privacy_clear", "accessibility", "push_deep_links", "upgrade", "background_resume", "branding_screens",
)

def evidence_template():
    return {"schema": 2, "environment": "", "platform": "", "device_model": "", "os_version": "",
            "artifact_sha256": "", "tested_by": "", "tested_at": "",
            "results": {key: "pending" for key in DEVICE_CHECKS}, "notes": ""}

def check_device_evidence(document, artifact: Path, platform):
    """Validate shape and exact artifact binding, not authenticity of a human test report."""
    if not isinstance(document,dict) or set(document)!=set(evidence_template()):
        raise ValueError("Invalid evidence schema")
    if document["schema"] != 2 or platform not in ("android","ios") or document["platform"] != platform:
        raise ValueError("Device platform mismatch")
    if document["environment"] != "physical_device":
        raise ValueError("Physical-device evidence required")
    for key in ("device_model","os_version","tested_by","tested_at"):
        if not isinstance(document[key],str) or not document[key].strip() or len(document[key])>200:
            raise ValueError("Missing bounded device evidence field: "+key)
    try:
        timestamp = datetime.fromisoformat(document["tested_at"])
        if timestamp.tzinfo is None:
            raise ValueError("Timezone required")
    except ValueError as exc:
        raise ValueError("Use an ISO 8601 test timestamp with timezone") from exc
    if not isinstance(document["notes"],str) or len(document["notes"])>10000:
        raise ValueError("Invalid evidence notes")
    if not isinstance(document["artifact_sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",document["artifact_sha256"]):
        raise ValueError("Invalid artifact digest")
    with artifact.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=document["artifact_sha256"]:
            raise ValueError("Device evidence belongs to a different artifact")
    results=document["results"]
    if not isinstance(results,dict) or set(results)!=set(DEVICE_CHECKS) or any(v!="pass" for v in results.values()):
        raise ValueError("Physical-device matrix is not complete")
    return {"status":"owner_report_checked", "independent_verification":False}

def require_build_ready() -> None:
    raise BuildUnavailable("Stable publication remains disabled pending verified physical-device evidence, dependency/license review, owner approval and distribution signing. Candidate builds are separate.")

if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Device evidence helper (no automatic certification)")
    sub=parser.add_subparsers(dest="command",required=True)
    template=sub.add_parser("template")
    template.add_argument("output",type=Path)
    check=sub.add_parser("check")
    check.add_argument("platform",choices=("android","ios"))
    check.add_argument("artifact",type=Path)
    check.add_argument("evidence",type=Path)
    args=parser.parse_args()
    if args.command=="template":
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(evidence_template(),stream,indent=2)
    else:
        with args.evidence.open("rb") as stream:
            data=stream.read(32769)
        if len(data)>32768:
            raise ValueError("Evidence too large")
        print(json.dumps(check_device_evidence(json.loads(data),args.artifact,args.platform),indent=2))
