"""Fact-grounded cold-email drafting (no LLM, no paid API).

Every sentence is assembled from a *fact* that exists in the database or in the user's profile.
The list of facts is returned with the draft and shown in the UI, so the user can verify each
personalisation before sending. When data is thin the draft gets more generic, never more creative.
"""
from __future__ import annotations

import re
from typing import Any

from .vocabulary import extract_concepts

PURPOSES = {
    "job": ("explore full-time roles", "I'd love to learn whether there's a fit for someone like me on the team"),
    "internship": ("explore internship opportunities", "I'd love to know if you are open to interns this season"),
    "collaboration": ("explore a collaboration", "I'd love to explore whether a small collaboration could be useful"),
    "advice": ("ask for a little advice", "I'd value your perspective on a couple of questions about building in this space"),
    "partnership": ("explore a partnership", "I'd like to see whether a partnership could make sense for both sides"),
    "feedback": ("get feedback on something I've built", "I'd really value your feedback on what I've built"),
}

ASKS = [
    "Would you be open to a 15-minute call in the next couple of weeks?",
    "If it's useful, I can send a short note with specifics — or would a quick 15-minute chat work better?",
    "Would you be open to a brief conversation, or could you point me to the right person on your team?",
]

SECTOR_PHRASES = {
    "AI / ML": "AI", "AI Infrastructure": "AI infrastructure", "Conversational AI": "conversational AI",
    "Developer Tools": "developer tools", "B2B SaaS": "B2B SaaS", "Enterprise Software": "enterprise software",
    "Fintech Infrastructure": "fintech infrastructure", "HR Tech": "HR tech", "Marketing Tech": "marketing tech",
    "Deep Tech": "deep tech",
}


def _g(obj: Any, key: str, default=None):
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def _first_sentence(text: str | None, limit: int = 160) -> str:
    if not text:
        return ""
    s = re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0].rstrip(".")
    if len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0] + "…"
    return s


def _lc_first(s: str) -> str:
    """Lower-case the first letter unless the first word is an acronym/proper token like 'ML' or 'AWS'."""
    if not s:
        return s
    first = s.split(" ", 1)[0]
    if len(first) > 1 and first.isupper():
        return s
    return s[:1].lower() + s[1:]


def _poss(name: str) -> str:
    return f"{name}'" if name.endswith("s") else f"{name}'s"


def _with_article(headline: str) -> str:
    h = headline.strip()
    low = h.lower()
    if low.startswith(("a ", "an ", "the ", "currently ", "working ")):
        return h[:1].lower() + h[1:]
    h = _lc_first(h)
    first = h.split(" ", 1)[0]
    vowel_sound = h[:1].lower() in "aeiou" or (first.isupper() and first[:1] in "AEFHILMNORSX")
    return ("an " if vowel_sound else "a ") + h


def first_name(full: str | None) -> str:
    parts = (full or "").replace("Dr.", "").split()
    return parts[0] if parts else "there"


def _best_entry(entries: list, concepts: set[str], text_keys=("title", "company", "description")) -> dict | None:
    best, best_n = None, -1
    for e in entries or []:
        if not isinstance(e, dict):
            continue
        text = " ".join(str(e.get(k) or "") for k in text_keys + ("name",))
        n = len(set(extract_concepts(text)) & concepts)
        if n > best_n:
            best, best_n = e, n
    return best if best_n > 0 else (entries[0] if entries and isinstance(entries[0], dict) else None)


def generate_email(profile: Any, founder: Any, startup: Any, match: dict | None = None, variant: int = 0) -> dict:
    facts: list[dict] = []

    def fact(claim: str, source_type: str, url: str | None = None) -> None:
        facts.append({"claim": claim, "source": source_type, "url": url})

    f_name = _g(founder, "name")
    designation = _g(founder, "designation")
    s_name = _g(startup, "name")
    sector = _g(startup, "sector") or ""
    purpose_key = _g(profile, "outreach_purpose") or "job"
    purpose_phrase, purpose_line = PURPOSES.get(purpose_key, PURPOSES["job"])
    user_name = _g(profile, "full_name") or "[Your name]"

    fact(f"{f_name} is {designation or 'a founder'} at {s_name}", "founder", _g(founder, "source_url"))

    # Startup focus: only concepts literally present in the sourced description.
    desc_concepts = extract_concepts(_g(startup, "description"))
    matched = set((match or {}).get("matched_keywords", []))
    focus = [c for c in desc_concepts if c in matched] or list(desc_concepts)[:2]
    sector_phrase = SECTOR_PHRASES.get(sector, "technology")
    if focus:
        focus_text = " and ".join(desc_concepts[c] for c in focus[:2])
        fact(f"{_poss(s_name)} public description mentions: {', '.join(desc_concepts[c] for c in focus[:2])}",
             "startup", _g(startup, "source_url"))
    if sector:
        fact(f"{s_name} is categorised as {sector}", "startup", _g(startup, "source_url"))

    # ---- opening
    openers = []
    if focus:
        openers.append(f"I came across {s_name} while researching {sector_phrase} startups in India, and your work on {focus_text} caught my attention.")
        openers.append(f"I've been looking closely at teams building {sector_phrase} in India, and {_poss(s_name)} focus on {focus_text} stood out.")
    openers.append(f"I came across {s_name} while researching {sector_phrase} startups in India.")
    opening = openers[variant % len(openers)]

    # ---- why you
    role_bit = f"As {designation} of {s_name}" if designation else f"As a founder of {s_name}"
    reason = f"{role_bit}, you're the person I most wanted to reach — I'm writing to {purpose_phrase}."

    # ---- connection to the user's own experience (profile facts only)
    p_concepts = set(matched)
    # Phrase overlaps in the user's own words (the keyword from their skills list), not internal concept labels.
    own_skills = {}
    for sk in _g(profile, "skills") or []:
        for concept in extract_concepts(str(sk), "skill"):
            own_skills.setdefault(concept, str(sk))
    # Only concepts found in the startup's own sourced text: sector-implied concepts are a matching aid, not a fact
    # about the company, so they never appear in a sentence such as "maps closely to X's space".
    implied = set((match or {}).get("implied_by_sector", []))
    skills_hit = [own_skills[k] for k in (match or {}).get("matched_keywords", []) if k in own_skills and k not in implied]
    connection_parts = []
    headline = _g(profile, "headline")
    if headline:
        connection_parts.append(f"I'm {_with_article(headline)}".rstrip(".") + ".")
        fact(f"Your headline: {headline}", "profile")
    exp = _best_entry(_g(profile, "experience") or [], p_concepts)
    if exp and exp.get("title"):
        where = f" at {exp['company']}" if exp.get("company") else ""
        what = _first_sentence(exp.get("description"), 140)
        connection_parts.append(f"Most recently I worked as {exp['title']}{where}" + (f", where I {_lc_first(what)}." if what and not what.lower().startswith(("i ", "we ")) else "."))
        fact(f"Experience: {exp['title']}{where}", "profile")
    proj = _best_entry(_g(profile, "projects") or [], p_concepts, ("name", "description"))
    if proj and proj.get("name"):
        pdesc = _first_sentence(proj.get("description"), 120)
        connection_parts.append(f"I also built {proj['name']}" + (f" — {_lc_first(pdesc)}." if pdesc else "."))
        fact(f"Project: {proj['name']}", "profile")
    if skills_hit:
        connection_parts.append(f"That work maps closely to {_poss(s_name)} space: {', '.join(skills_hit[:3])}.")
        fact(f"Overlapping skills: {', '.join(skills_hit[:3])}", "match")
    if not connection_parts:
        connection_parts.append("[Add one or two sentences about your most relevant experience — your profile has no experience or projects yet.]")
    connection = " ".join(connection_parts)

    note = (_g(profile, "outreach_note") or "").strip()
    if note:
        fact("Your outreach note", "profile")

    ask = ASKS[variant % len(ASKS)]
    links = [l for l in (_g(profile, "links") or []) if l][:2]
    signature = "\n".join([user_name] + links)

    body_parts = [f"Hi {first_name(f_name)},", opening, reason, connection]
    if note:
        body_parts.append(note)
    body_parts += [f"{purpose_line}. {ask}", f"Thanks for your time,\n{signature}"]
    body = "\n\n".join(body_parts)

    subject_options = [
        f"{purpose_phrase.capitalize()} at {s_name}",
        f"{(headline or 'Engineer').split(' — ')[0].split(' | ')[0][:50]} interested in {s_name}",
        f"Quick question about {s_name}",
    ]
    subject = subject_options[variant % len(subject_options)]
    return {"subject": subject, "body": body, "facts_used": facts, "variant": variant}


def build_eml(from_addr: str, to_addr: str, subject: str, body: str) -> str:
    from email.message import EmailMessage
    from email.utils import formatdate, make_msgid

    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = f"[TEST] {subject}"
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="founderscope.local")
    msg["X-FounderScope-Mode"] = "test-only"
    msg["X-Unsent"] = "1"  # Outlook/Thunderbird open it as an editable draft
    msg.set_content(body)
    return msg.as_string()
