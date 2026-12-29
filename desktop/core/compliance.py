"""Offline store-readiness report. Never submits, certifies or grants store approval."""
import hashlib
import json
from urllib.parse import urlsplit

POLICY_REFERENCES = {
    "apple_review": "https://developer.apple.com/app-store/review/guidelines/",
    "apple_sdk": "https://developer.apple.com/support/upcoming-requirements/",
    "apple_privacy": "https://developer.apple.com/documentation/bundleresources/privacy_manifest_files",
    "play_policy": "https://support.google.com/googleplay/android-developer/answer/18977446",
    "play_target": "https://support.google.com/googleplay/android-developer/answer/11926878",
    "play_privacy": "https://support.google.com/googleplay/android-developer/answer/10144311",
    "play_deletion": "https://support.google.com/googleplay/android-developer/answer/13327111",
}

def validate_policy_links(project):
    for name in ("privacy_url", "deletion_url"):
        value = getattr(project.branding.features, name)
        if value and urlsplit(value).hostname not in project.config.navigation_domains:
            raise ValueError("Privacy and account deletion links must use an ownership-verified domain.")

def project_digest(project):
    canonical = {
        "config": project.config.model_dump(mode="json"),
        "branding": project.branding.model_dump(mode="json"),
        "icon_sha256": hashlib.sha256(project.icon).hexdigest() if project.icon else None,
    }
    return hashlib.sha256(json.dumps(canonical, ensure_ascii=True, sort_keys=True).encode()).hexdigest()

def assess(project, ownership=None):
    """Report observed local conditions separately from owner-only evidence."""
    validate_policy_links(project)
    f = project.branding.features
    c = project.config
    verified = ownership is not None and ownership.permits(c)
    checks = {
        "domain_control": bool(verified),
        "privacy_policy_link_configured": bool(f.privacy_url),
        "account_deletion_link_configured": bool(f.deletion_url),
        "native_value_features_configured": bool(f.offline or f.files or f.sharing or f.ios_push or f.firebase_app_id),
        "ios_app_bound_domain_limit": len(c.navigation_domains) <= 10,
        "custom_icon_configured": project.icon is not None,
    }
    return {
        "schema": 1, "project_sha256": project_digest(project),
        "app_name": c.app_name, "android_package": c.android_package, "ios_bundle": c.ios_bundle,
        "version": c.version_name, "build": c.build_number,
        "privacy_url": f.privacy_url or None, "account_deletion_url": f.deletion_url or None,
        "local_checks": checks, "android_target_api": 36, "ios_minimum_sdk": 26,
        "owner_review_required": [
            "Confirm rights to all websites, content and branding",
            "Verify meaningful app-specific functionality and accessible responsive experience",
            "Verify privacy policy covers website, SDKs, storage, notifications and sharing",
            "Complete accurate Apple App Privacy and Google Data safety declarations",
            "If accounts can be created, verify in-app deletion and Play external deletion URL",
            "Review payments, login, content rating, age, regional and regulated-content rules",
            "Prepare screenshots, descriptions, contact details and review account if applicable",
            "Verify platform signing, real-device tests and current SDK submission requirements",
            "Submit through owner's store accounts and obtain actual review decision",
        ],
        "policy_references": POLICY_REFERENCES,
        "store_approval": False, "store_submission_ready": False,
        "status": "owner_review_required",
    }

def write_report(project, ownership, path):
    report = assess(project, ownership)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=True, indent=2)
    return report
