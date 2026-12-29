"""Foundation CLI: validate local configuration only, without visiting websites."""
import argparse
import json
from pathlib import Path

from pydantic import ValidationError

from desktop.core.config import ProjectConfig

MAX_CONFIG_BYTES = 64 * 1024

def main() -> int:
    parser = argparse.ArgumentParser(description="Web2Native Studio — Phase 1 configuration validation")
    parser.add_argument("config", type=Path, help="Local project JSON file")
    args = parser.parse_args()
    try:
        with args.config.open("rb") as handle:
            raw = handle.read(MAX_CONFIG_BYTES + 1)
        if len(raw) > MAX_CONFIG_BYTES:
            raise ValueError("Config exceeds 64 KiB")
        project = ProjectConfig.model_validate_json(raw)
    except ValidationError as exc:
        for issue in exc.errors(include_input=False, include_context=False, include_url=False):
            print(f"Invalid field: {'.'.join(map(str, issue['loc'])) or 'project'} ({issue['type']})")
        return 2
    except (OSError, ValueError):
        print("Unable to read a valid bounded project file.")
        return 2
    print(json.dumps({"configuration": "valid", "navigation_domains": project.navigation_domains,
                      "ownership_verified": False, "build_ready": False}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
