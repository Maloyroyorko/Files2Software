"""Default-deny store-release gate; the Android build workflow is separate."""
from enum import Enum

class ReleaseStatus(str, Enum):
    FOUNDATION_ONLY = "foundation_only"

class BuildUnavailable(RuntimeError):
    pass

def require_build_ready() -> None:
    raise BuildUnavailable("Store release and automatic publishing are disabled pending compliance checks and owner approval.")
