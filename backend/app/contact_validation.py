"""Contact-information validation.

What these checks CAN tell us:
  * the address is syntactically valid,
  * its domain matches the startup's official website domain,
  * it was printed on an official/public page (provenance + evidence quote),
  * (optionally, offline script only) the domain publishes MX records.

What they CANNOT tell us: that the mailbox exists, that a specific person reads it, or that a
message will be delivered. A passing MX lookup only proves the domain accepts mail in general.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
CONTACT_TYPES = {"founder_public", "company_general"}

STATUS_VERIFIED = "verified_public_source"   # published on an official page whose domain matches
STATUS_SOURCED = "sourced_unconfirmed"       # published on a public page, but domain mismatch / non-official
STATUS_INVALID = "invalid"

STATUS_LABELS = {
    STATUS_VERIFIED: "Published on official source",
    STATUS_SOURCED: "Public source, unconfirmed",
    STATUS_INVALID: "Invalid",
    "unavailable": "Not publicly available",
}


def domain_of(url_or_email: str | None) -> str | None:
    if not url_or_email:
        return None
    s = url_or_email.strip().lower()
    if "@" in s and "://" not in s:
        host = s.rsplit("@", 1)[1]
    else:
        if "://" not in s:
            s = "https://" + s
        host = urlparse(s).hostname or ""
    host = host.removeprefix("www.")
    return host or None


def same_org(a: str | None, b: str | None) -> bool:
    """True when two hosts share a registrable domain (handles subdomains like in.company.com)."""
    if not a or not b:
        return False
    return a == b or a.endswith("." + b) or b.endswith("." + a) or _registrable(a) == _registrable(b)


_SECOND_LEVEL = {"co.in", "org.in", "net.in", "ac.in", "gov.in", "co.uk", "com.au", "com.sg"}


def _registrable(host: str) -> str:
    parts = host.split(".")
    n = 3 if ".".join(parts[-2:]) in _SECOND_LEVEL else 2
    return ".".join(parts[-n:])


def validate_contact(email: str, contact_type: str, source_url: str, website: str | None) -> dict:
    email = (email or "").strip().lower()
    syntax_ok = bool(EMAIL_RE.match(email))
    email_domain = domain_of(email) if syntax_ok else None
    site_domain = domain_of(website)
    src_domain = domain_of(source_url)
    domain_match = same_org(email_domain, site_domain)
    official_source = same_org(src_domain, site_domain)

    checks = {
        "syntax_valid": syntax_ok,
        "domain_matches_website": domain_match,
        "published_on_official_site": official_source,
        "has_source_url": bool(source_url),
        "mx_checked": False,
    }
    if not syntax_ok or contact_type not in CONTACT_TYPES or not source_url:
        status, confidence = STATUS_INVALID, "low"
    elif domain_match and official_source:
        status, confidence = STATUS_VERIFIED, "high"
    elif domain_match or official_source:
        status, confidence = STATUS_SOURCED, "medium"
    else:
        status, confidence = STATUS_SOURCED, "low"
    return {"email": email, "status": status, "confidence": confidence, "checks": checks}


def mx_lookup(domain: str, timeout: float = 4.0) -> bool | None:
    """Return True/False if MX records exist, None if the check could not run (no dnspython/offline)."""
    try:
        import dns.resolver  # type: ignore
    except ImportError:
        return None
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=timeout)
        return len(answers) > 0
    except Exception:
        return False
