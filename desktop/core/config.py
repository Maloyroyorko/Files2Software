"""Versioned, non-secret project configuration."""
import ipaddress
import re
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
PACKAGE = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+\Z")
BUNDLE = re.compile(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\Z")

def normalize_host(host: str) -> str:
    host = host.lower()
    if not host.isascii() or len(host) > 253 or host.endswith("."):
        raise ValueError("Use an explicit ASCII DNS domain without a trailing dot")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError("IP literals are not supported")
    parts = host.split(".")
    if len(parts) < 2 or any(not HOST_LABEL.fullmatch(p) for p in parts):
        raise ValueError("A valid DNS domain is required")
    if not any(c.isalpha() for c in parts[-1]) or parts[-1] in {"local", "localhost", "internal", "test", "invalid", "onion", "example"}:
        raise ValueError("A public DNS domain is required")
    return host


def validate_url(value: str) -> str:
    if not value.isascii() or any(ord(c) <= 32 or ord(c) == 127 for c in value) or "\\" in value:
        raise ValueError("URL must be ASCII without whitespace or backslashes")
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError as exc:
        raise ValueError("Malformed URL") from exc
    if url.scheme != "https" or not url.hostname or url.username is not None or url.password is not None:
        raise ValueError("An HTTPS URL without credentials is required")
    if port not in (None, 443) or url.fragment or url.query:
        raise ValueError("Use HTTPS port 443 without a query or fragment")
    host = normalize_host(url.hostname)
    if url.netloc.lower() not in {host, f"{host}:443"}:
        raise ValueError("Invalid URL authority")
    return f"https://{host}{url.path or '/'}"


class ProjectConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, str_strip_whitespace=False)
    schema_version: int = Field(default=1, ge=1, le=1)
    app_name: str = Field(min_length=1, max_length=60)
    website_url: str = Field(max_length=2048)
    android_package: str = Field(min_length=3, max_length=150)
    ios_bundle: str = Field(min_length=3, max_length=150)
    version_name: str = Field(default="1.0.0", pattern=r"^[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}$")
    build_number: int = Field(default=1, ge=1, le=2_100_000_000)
    allowed_domains: tuple[str, ...] = Field(default=(), max_length=20)

    @field_validator("app_name")
    @classmethod
    def name_valid(cls, value: str) -> str:
        if value != value.strip() or not value.isprintable():
            raise ValueError("Use a printable app name without surrounding whitespace")
        return value

    @field_validator("website_url")
    @classmethod
    def url_valid(cls, value: str) -> str:
        return validate_url(value)

    @field_validator("android_package")
    @classmethod
    def android_valid(cls, value: str) -> str:
        if not PACKAGE.fullmatch(value):
            raise ValueError("Use a lowercase reverse-DNS package identifier")
        return value

    @field_validator("ios_bundle")
    @classmethod
    def ios_valid(cls, value: str) -> str:
        if not BUNDLE.fullmatch(value):
            raise ValueError("Use a reverse-DNS bundle identifier")
        return value

    @field_validator("allowed_domains")
    @classmethod
    def domains_valid(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        normalized = tuple(normalize_host(value) for value in values)
        if len(set(normalized)) != len(normalized):
            raise ValueError("Duplicate domain")
        return normalized

    @model_validator(mode="after")
    def primary_domain_required(self):
        host = urlsplit(self.website_url).hostname
        if self.allowed_domains and host not in self.allowed_domains:
            raise ValueError("The website domain must be in the domain allowlist")
        return self

    @property
    def navigation_domains(self) -> tuple[str, ...]:
        return self.allowed_domains or (urlsplit(self.website_url).hostname,)
