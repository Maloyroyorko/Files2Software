"""Explicit HTTPS domain-control challenge, using only a fixed verification endpoint."""
from dataclasses import dataclass
import hashlib
import hmac
import http.client
import ipaddress
import secrets
import socket
import ssl
import time
from desktop.core.config import ProjectConfig, normalize_host

PATH = "/.well-known/web2native-verification.txt"
TTL = 900

def digest(config: ProjectConfig) -> str:
    return hashlib.sha256(config.model_dump_json().encode()).hexdigest()

def fetch_challenge(domain: str) -> bytes:
    """No proxy, redirects, arbitrary paths, or private network connections."""
    domain = normalize_host(domain)
    addresses = socket.getaddrinfo(domain, 443, type=socket.SOCK_STREAM)
    if not addresses or not all(ipaddress.ip_address(a[4][0]).is_global and not ipaddress.ip_address(a[4][0]).is_multicast for a in addresses):
        raise ValueError("Domain does not resolve exclusively to public addresses")
    family, kind, proto, _, sockaddr = addresses[0]
    context = ssl.create_default_context()
    with socket.socket(family, kind, proto) as raw:
        raw.settimeout(5)
        raw.connect(sockaddr)
        with context.wrap_socket(raw, server_hostname=domain) as channel:
            channel.sendall(f"GET {PATH} HTTP/1.1\r\nHost: {domain}\r\nConnection: close\r\nAccept: text/plain\r\n\r\n".encode("ascii"))
            response = http.client.HTTPResponse(channel)
            response.begin()
            if response.status != 200 or response.getheader("Content-Type", "").split(";")[0].strip().lower() != "text/plain":
                raise ValueError("Verification requires a direct HTTPS text/plain response (200)")
            payload = response.read(256)
            if len(payload) >= 256:
                raise ValueError("Verification response too large")
            return payload

@dataclass
class OwnershipSession:
    config_hash: str
    domains: tuple[str, ...]
    token: str
    expires: float
    verified: bool = False

    @classmethod
    def start(cls, config):
        return cls(digest(config), config.navigation_domains, secrets.token_hex(32), time.monotonic() + TTL)

    def verify(self):
        self.verified = False
        if time.monotonic() >= self.expires:
            raise ValueError("Challenge expired; create a new one")
        expected = self.token.encode("ascii")
        for domain in self.domains:
            if not hmac.compare_digest(fetch_challenge(domain).strip(), expected):
                raise ValueError("Domain control challenge did not match")
            if time.monotonic() >= self.expires:
                raise ValueError("Challenge expired")
        self.verified = True

    def permits(self, config):
        return (self.verified and time.monotonic() < self.expires
                and self.config_hash == digest(config)
                and self.domains == config.navigation_domains)
