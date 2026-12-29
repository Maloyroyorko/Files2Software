import json
import unittest

from pydantic import ValidationError
from desktop.core.config import ProjectConfig
from desktop.core.release_gate import BuildUnavailable, require_build_ready

BASE = dict(app_name="Web Security Insights", website_url="https://www.websecurityinsights.my.id/",
            android_package="id.my.websecurityinsights.app", ios_bundle="id.my.websecurityinsights.app")

class ConfigTests(unittest.TestCase):
    def test_valid_config(self):
        project = ProjectConfig(**BASE)
        self.assertEqual(project.navigation_domains, ("www.websecurityinsights.my.id",))
        self.assertEqual(project.schema_version, 1)

    def test_json_roundtrip(self):
        project = ProjectConfig(**BASE, allowed_domains=("www.websecurityinsights.my.id",))
        self.assertEqual(project, ProjectConfig.model_validate_json(project.model_dump_json()))

    def test_normalization(self):
        project = ProjectConfig(**(BASE | {"website_url": "https://WWW.WEBSECURITYINSIGHTS.MY.ID:443"}))
        self.assertEqual(project.website_url, BASE["website_url"])

    def test_reject_invalid_urls(self):
        for value in ("http://example.com", "https://localhost", "https://127.0.0.1",
                      "https://example.com:8080", "https://user:pass@example.com",
                      "https://example.com/#page", "https://example.com/?token=hidden",
                      "https://example.com\\path", "https://example.com\n", "https://example.com.",
                      "https://site.local", "https://[::1]", "https://a..com", "https://123.456"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                ProjectConfig(**(BASE | {"website_url": value}))

    def test_reject_invalid_identity(self):
        for key, value in (("android_package", "One.Package"), ("android_package", "single"),
                           ("ios_bundle", "com.example/app"), ("app_name", " app"),
                           ("app_name", "app\nname"), ("version_name", "latest"),
                           ("build_number", 0), ("build_number", "1"),
                           ("schema_version", 2)):
            with self.subTest(key=key, value=value), self.assertRaises(ValidationError):
                ProjectConfig(**(BASE | {key: value}))

    def test_no_unrecognized_or_secret_fields(self):
        for key in ("password", "ownership_verified", "signing_key", "arbitrary_command"):
            with self.subTest(key=key), self.assertRaises(ValidationError):
                ProjectConfig(**BASE, **{key: "not allowed"})

    def test_explicit_allowlist(self):
        with self.assertRaises(ValidationError):
            ProjectConfig(**BASE, allowed_domains=("example.com",))
        project = ProjectConfig(**BASE, allowed_domains=("www.websecurityinsights.my.id", "api.websecurityinsights.my.id"))
        self.assertEqual(len(project.navigation_domains), 2)

    def test_no_wildcards_or_duplicates(self):
        for domains in (("*.example.com",), ("example.com", "EXAMPLE.COM")):
            with self.subTest(domains=domains), self.assertRaises(ValidationError):
                ProjectConfig(**BASE, allowed_domains=domains)

    def test_frozen(self):
        project = ProjectConfig(**BASE)
        with self.assertRaises(ValidationError):
            project.website_url = "https://example.com"

    def test_build_gate(self):
        with self.assertRaises(BuildUnavailable):
            require_build_ready()

if __name__ == "__main__":
    unittest.main()
