"""Local, free CV parsing: PyMuPDF (PDF) / python-docx (DOCX) + heuristic section parsing.

The output is a *draft* profile. Nothing is persisted here and the uploaded file is never stored;
the user always reviews and edits the draft before saving.
"""
from __future__ import annotations

import io
import re
import zipfile

from .config import MAX_PDF_PAGES
from .vocabulary import CONCEPTS, extract_concepts

MAX_DOCX_UNCOMPRESSED = 50 * 1024 * 1024
PDF_MAGIC = b"%PDF"
DOCX_MAGIC = b"PK\x03\x04"


class CVParseError(ValueError):
    pass


SECTION_ALIASES = {
    "summary": ["summary", "profile", "about me", "objective", "professional summary", "career objective"],
    "skills": ["skills", "technical skills", "core skills", "skills & tools", "technologies", "tech stack", "key skills"],
    "experience": ["experience", "work experience", "professional experience", "employment", "internships",
                   "work history", "internship experience"],
    "education": ["education", "academic background", "academics", "qualifications"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "selected projects"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments", "certifications",
                     "awards & achievements", "publications", "positions of responsibility"],
}
_HEADING_LOOKUP = {alias: sec for sec, aliases in SECTION_ALIASES.items() for alias in aliases}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:linkedin\.com/in/[\w-]+|github\.com/[\w-]+|[\w-]+\.(?:dev|me|io)(?:/[\w-]*)?)", re.I)
DATE_RANGE_RE = re.compile(
    r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s*\d{2,4}|\d{1,2}/\d{4}|\b(?:19|20)\d{2}\b)"
    r"\s*(?:-|–|—|to)\s*"
    r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s*\d{2,4}|\d{1,2}/\d{4}|\b(?:19|20)\d{2}\b|present|current|now)",
    re.I,
)
DEGREE_RE = re.compile(r"\b(b\.?\s?tech|m\.?\s?tech|b\.?e\.?|m\.?e\.?|b\.?sc|m\.?sc|bca|mca|mba|ph\.?d|bachelor|master|diploma|b\.?com|class xii|class x|hsc|ssc)\b", re.I)
LINK_LABELS = {"github", "link", "demo", "live", "code", "website", "live demo", "repo", "paper"}
BULLET_RE = re.compile(r"^[•●▪–\-\*•·▪►]\s*")


def extract_text(filename: str, content: bytes) -> str:
    name = (filename or "").lower()
    if not content:
        raise CVParseError("The uploaded file is empty.")
    if name.endswith(".pdf"):
        if not content.startswith(PDF_MAGIC):
            raise CVParseError("This file has a .pdf extension but is not a valid PDF.")
        try:
            import fitz  # PyMuPDF
        except ImportError as exc:  # pragma: no cover
            raise CVParseError("PDF support is not installed on the server (PyMuPDF).") from exc
        try:
            with fitz.open(stream=content, filetype="pdf") as doc:
                if doc.is_encrypted:
                    raise CVParseError("The PDF is password protected.")
                if doc.page_count > MAX_PDF_PAGES:
                    raise CVParseError(f"The PDF has {doc.page_count} pages. Resumes up to {MAX_PDF_PAGES} pages are supported.")
                text = "\n".join(page.get_text("text") for page in doc)
        except CVParseError:
            raise
        except Exception as exc:
            raise CVParseError("The PDF could not be read. It may be corrupted.") from exc
    elif name.endswith(".docx"):
        if not content.startswith(DOCX_MAGIC):
            raise CVParseError("This file has a .docx extension but is not a valid Word document.")
        try:
            import docx  # python-docx
        except ImportError as exc:
            raise CVParseError("DOCX support is not installed on the server; please upload a PDF.") from exc
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                if sum(i.file_size for i in z.infolist()) > MAX_DOCX_UNCOMPRESSED:
                    raise CVParseError("The Word document is too large once decompressed.")
            d = docx.Document(io.BytesIO(content))
            text = "\n".join(p.text for p in d.paragraphs)
        except CVParseError:
            raise
        except Exception as exc:
            raise CVParseError("The Word document could not be read.") from exc
    else:
        raise CVParseError("Unsupported file type. Upload a PDF or DOCX resume.")
    if len(text.strip()) < 40:
        raise CVParseError("No readable text found. If this is a scanned resume, please use manual entry.")
    return text


def _clean(line: str) -> str:
    return BULLET_RE.sub("", line.replace(" ", " ")).strip()


def _heading(line: str) -> str | None:
    l = re.sub(r"[:|]+$", "", line.strip().lower())
    l = re.sub(r"\s+", " ", l)
    if len(l) > 40:
        return None
    return _HEADING_LOOKUP.get(l)


def split_sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    header: list[str] = []
    sections: dict[str, list[str]] = {}
    current = None
    for raw in text.splitlines():
        line = _clean(raw)
        if not line:
            continue
        sec = _heading(line)
        if sec:
            current = sec
            sections.setdefault(sec, [])
            continue
        (sections[current] if current else header).append(line)
    return header, sections


def _guess_name(header: list[str]) -> str | None:
    for line in header[:5]:
        if EMAIL_RE.search(line) or any(ch.isdigit() for ch in line) or "http" in line.lower():
            continue
        words = re.sub(r"\(.*?\)", "", line).split()
        if 1 < len(words) <= 5 and all(w[0].isalpha() for w in words):
            return line.title() if line.isupper() else line
    return None


def _is_date_line(line: str) -> bool:
    m = DATE_RANGE_RE.search(line)
    return bool(m) and len(DATE_RANGE_RE.sub("", line).strip(" ,|()–-")) < 4


def _entries(lines: list[str]) -> list[list[str]]:
    """Group lines into entries. A line containing a date range starts a new entry; when the date sits
    on its own line, the line just before it (the title) moves into the new entry too."""
    entries: list[list[str]] = []
    for line in lines:
        # A dated line starts a new entry unless it is a bare date line directly under a one-line title.
        if DATE_RANGE_RE.search(line) and entries and (len(entries[-1]) > 1 or not _is_date_line(line)):
            if _is_date_line(line):
                title = entries[-1].pop()
                entries.append([title, line])
            else:
                entries.append([line])
        elif not entries:
            entries.append([line])
        else:
            entries[-1].append(line)
    return [e for e in entries if e]


def _parse_experience(lines: list[str]) -> list[dict]:
    out = []
    for e in _entries(lines):
        period_m = DATE_RANGE_RE.search(" ".join(e[:3]))
        rest = list(e)
        title_line = DATE_RANGE_RE.sub("", rest.pop(0)).strip(" ,|–-")
        if rest and _is_date_line(rest[0]):
            rest.pop(0)
        parts = [p.strip() for p in re.split(r"\s+(?:at|@)\s+|\s*[|,–—]\s*", title_line) if p.strip()]
        title = parts[0] if parts else title_line
        company = parts[1] if len(parts) > 1 else ""
        if not company and rest and len(rest[0]) < 60 and not rest[0].endswith("."):
            company = DATE_RANGE_RE.sub("", rest.pop(0)).strip(" ,|")
        # drop a short location line ("Noida, Uttar Pradesh", "Remote")
        if rest and len(rest[0]) < 40 and not rest[0].endswith("."):
            rest.pop(0)
        out.append({"title": title[:120], "company": company[:120], "period": period_m.group(0) if period_m else "",
                    "description": " ".join(rest)[:800]})
    return [x for x in out if x["title"]][:8]


def _parse_education(lines: list[str]) -> list[dict]:
    out = []
    for e in _entries(lines):
        joined = " ".join(e)
        m = DATE_RANGE_RE.search(joined) or re.search(r"\b(19|20)\d{2}\b", joined)
        degree_line = next((l for l in e if DEGREE_RE.search(l)), e[0])
        inst_line = next((l for l in e if re.search(r"(university|institute|college|school|iit|nit|iiit|bits)", l, re.I)), "")
        if inst_line and inst_line == degree_line:
            m2 = re.match(r"^(.*?),\s*([^,]*(?:university|institute|college|school|iit|nit|iiit|bits).*)$", DATE_RANGE_RE.sub("", degree_line), re.I)
            if m2:
                out.append({"degree": m2.group(1).strip()[:160], "institution": m2.group(2).strip(" ,|")[:160],
                            "period": m.group(0) if m else ""})
                continue
        out.append({"degree": DATE_RANGE_RE.sub("", degree_line).strip(" ,|")[:160],
                    "institution": DATE_RANGE_RE.sub("", inst_line).strip(" ,|")[:160] if inst_line != degree_line else "",
                    "period": m.group(0) if m else ""})
    return out[:5]


def _parse_projects(lines: list[str]) -> list[dict]:
    out: list[dict] = []
    for line in lines:
        if line.strip().lower() in LINK_LABELS:
            continue
        # A short line (or one with a separator) is treated as a project title
        is_title = (len(line) < 70 and not line.endswith(".")) or re.match(r"^[^:]{3,60}[:|–—-]\s", line)
        if is_title or not out:
            m = re.match(r"^(.{3,80}?)(?:\s*[:|–—]\s+|\s+-\s+)(.*)$", line)
            name, desc = (m.group(1), m.group(2)) if m else (line, "")
            out.append({"name": name.strip()[:120], "description": desc.strip()})
        else:
            out[-1]["description"] = (out[-1]["description"] + " " + line).strip()
    for p in out:
        p["description"] = p["description"][:600]
    return out[:8]


def _parse_skills(lines: list[str], full_text: str) -> list[str]:
    skills: list[str] = []
    for line in lines:
        for tok in re.split(r"[,;|•·]", line):
            tok = re.sub(r"^[A-Za-z /&]{2,30}:\s*", "", tok.strip())   # "Languages: Python; Tools: Spark" -> "Python", "Spark"
            tok = tok.strip(" .")
            if 1 < len(tok) <= 40 and not tok.lower().startswith(("and ", "with ")):
                skills.append(tok)
    if not skills:  # fall back to vocabulary detection over the whole CV
        skills = list(extract_concepts(full_text, "skill").values())
    seen, out = set(), []
    for s in skills:
        if s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out[:40]


def parse_cv(filename: str, content: bytes) -> dict:
    text = extract_text(filename, content)
    header, sec = split_sections(text)
    emails = EMAIL_RE.findall(text)
    links = sorted({u if u.startswith("http") else "https://" + u for u in URL_RE.findall(text)})
    # Interests come from what the person did, not from section headings or the education block
    # ("Education" as a heading must not become an EdTech interest).
    interest_text = "\n".join(header + [l for k, v in sec.items() if k != "education" for l in v])
    detected_domains = [c for c, _ in extract_concepts(interest_text, "domain").items()]
    summary = " ".join(sec.get("summary", []))[:1000] or None
    headline = None
    for line in header[1:4]:
        if not EMAIL_RE.search(line) and not re.search(r"\d{5,}", line) and 3 < len(line) < 120:
            headline = line
            break
    found = [k for k in ("summary", "skills", "experience", "education", "projects", "achievements") if sec.get(k)]
    return {
        "full_name": _guess_name(header) or "",
        "headline": headline or "",
        "test_email": emails[0] if emails else "",
        "summary": summary or "",
        "skills": _parse_skills(sec.get("skills", []), text),
        "experience": _parse_experience(sec.get("experience", [])),
        "education": _parse_education(sec.get("education", [])),
        "projects": _parse_projects(sec.get("projects", [])),
        "achievements": [l for l in sec.get("achievements", [])][:12],
        "links": links[:6],
        "interests": detected_domains[:6],
        "meta": {
            "characters": len(text),
            "sections_found": found,
            "detected_skill_concepts": sorted(extract_concepts(text, "skill")),
            "note": "Extracted automatically with local heuristics — review every field before saving.",
        },
    }


__all__ = ["parse_cv", "extract_text", "CVParseError", "CONCEPTS"]
