"""Rate-limit client identification behind Cloudflare + a platform load balancer (audit finding: X-Forwarded-For spoofing).

Addresses: public resolver addresses stand in for real clients (used only as strings), 104.16.0.1 is in Cloudflare's
published range, 10.x is a platform-internal hop. Spoofed values (including documentation ranges such as 203.0.113.x,
which Python treats as non-global) sit to the left of what the proxies append and must never be chosen.
"""
import ipaddress

import pytest
from starlette.requests import Request

from app import auth
from app.auth import RateLimiter, client_ip

CF = "104.16.0.1"          # Cloudflare edge (published range)
INTERNAL = "10.20.30.40"   # platform-internal load balancer hop
REAL_A = "8.8.4.4"         # stand-ins for real public client addresses (only used as strings here)
REAL_B = "1.0.0.1"


def _req(xff: str | None, peer: str = "10.0.0.9") -> Request:
    headers = [(b"x-forwarded-for", xff.encode())] if xff is not None else []
    return Request({"type": "http", "headers": headers, "client": (peer, 1234), "method": "POST", "path": "/"})


def test_plain_request_through_cloudflare_and_load_balancer():
    assert client_ip(_req(f"{REAL_A}, {CF}, {INTERNAL}")) == REAL_A


def test_spoofed_left_entries_are_ignored():
    for spoof in ("203.0.113.77", "1.2.3.4", "127.0.0.1", "not-an-ip", f"{REAL_B}"):
        assert client_ip(_req(f"{spoof}, {REAL_A}, {CF}, {INTERNAL}")) == REAL_A


def test_spoofing_a_cloudflare_or_internal_address_does_not_help():
    assert client_ip(_req(f"{CF}, {INTERNAL}, {REAL_A}, {CF}, {INTERNAL}")) == REAL_A


def test_without_header_or_with_only_trusted_hops_the_peer_is_used():
    assert client_ip(_req(None, peer="9.9.9.9")) == "9.9.9.9"
    assert client_ip(_req(f"{CF}, {INTERNAL}", peer="9.9.9.9")) == "9.9.9.9"


def test_rate_limit_cannot_be_bypassed_by_rotating_x_forwarded_for():
    limiter = RateLimiter(limit=2)
    limiter(_req(f"5.5.5.1, {REAL_A}, {CF}, {INTERNAL}"))
    limiter(_req(f"5.5.5.2, {REAL_A}, {CF}, {INTERNAL}"))
    with pytest.raises(Exception) as exc:
        limiter(_req(f"5.5.5.3, {REAL_A}, {CF}, {INTERNAL}"))
    assert getattr(exc.value, "status_code", None) == 429


def test_different_real_clients_have_separate_buckets():
    limiter = RateLimiter(limit=1)
    limiter(_req(f"{REAL_A}, {CF}, {INTERNAL}"))
    limiter(_req(f"{REAL_B}, {CF}, {INTERNAL}"))          # a different client is not blocked
    with pytest.raises(Exception):
        limiter(_req(f"{REAL_A}, {CF}, {INTERNAL}"))


def test_extra_trusted_networks_are_configurable(monkeypatch):
    monkeypatch.setattr(auth, "_TRUSTED_NETS", auth._TRUSTED_NETS + [ipaddress.ip_network("8.8.4.0/24")])
    # If the platform added its own public hop, configuring it makes the next entry to the left the client.
    assert client_ip(_req(f"{REAL_B}, 8.8.4.4, {INTERNAL}")) == REAL_B


def test_api_rate_limit_ignores_spoofed_header(client, monkeypatch):
    monkeypatch.setattr(auth.create_limiter, "limit", 2)
    monkeypatch.setattr(auth.create_limiter, "hits", type(auth.create_limiter.hits)(auth.create_limiter.hits.default_factory))
    codes = [client.post("/api/demo", headers={"X-Forwarded-For": f"5.5.5.{i}, {REAL_A}, {CF}"}).status_code for i in range(3)]
    assert codes == [201, 201, 429]
