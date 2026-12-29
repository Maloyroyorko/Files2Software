"""Default-deny capability gate; no build engines are available in Phase 1."""
from enum import Enum

class ReleaseStatus(str, Enum):
    FOUNDATION_ONLY = "foundation_only"

class BuildUnavailable(RuntimeError):
    pass

def require_build_ready() -> None:
    raise BuildUnavailable("Builds are disabled until ownership verification, native build engines, signing, and release checks are implemented.")
