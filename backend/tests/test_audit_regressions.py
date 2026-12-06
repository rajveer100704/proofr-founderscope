"""Regression tests for defects found in the final assignment audit (synthetic data only)."""
import io

import docx

from app.cv_parser import parse_cv
from app.email_gen import generate_email
from app.matching import score_match
from app.vocabulary import extract_concepts

PROFILE = {"full_name": "Test Person", "headline": "Backend engineer", "skills": ["Python", "AWS"],
           "experience": [{"title": "Intern", "company": "Fictional Co", "description": "Built Python services."}]}
FOUNDER = {"name": "Asha K", "designation": "Co-founder & CEO", "background": None, "source_url": "https://s"}
# "Developer Tools" implies Cloud & DevOps (AWS) by sector, but the description never mentions it.
STARTUP = {"name": "Acme", "sector": "Developer Tools", "description": "An open-source internal tool builder for developers.",
           "source_url": "https://s", "stage": "Unknown", "headquarters": "Bengaluru"}


def _docx(text: str) -> bytes:
    d = docx.Document()
    for line in text.splitlines():
        d.add_paragraph(line)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def test_draft_never_presents_sector_implied_concepts_as_company_facts():
    match = score_match(PROFILE, FOUNDER, STARTUP)
    assert "Cloud & DevOps" in match["implied_by_sector"]          # precondition: AWS only matches by sector
    body = generate_email(PROFILE, FOUNDER, STARTUP, match)["body"]
    assert "AWS" not in body
    assert "space: AWS" not in body


def test_draft_still_names_overlaps_found_in_the_startup_text():
    startup = {**STARTUP, "description": "Open-source internal tool builder for developers, deployed on AWS."}
    match = score_match(PROFILE, FOUNDER, startup)
    assert "Cloud & DevOps" not in match["implied_by_sector"]
    assert "AWS" in generate_email(PROFILE, FOUNDER, startup, match)["body"]


def test_machine_learning_is_not_an_education_signal():
    assert "Education" not in extract_concepts("We build machine learning and deep learning systems", "domain")
    assert "Education" in extract_concepts("A learning platform for students", "domain")


def test_cv_education_heading_does_not_become_an_interest():
    cv = ("Priya Fictional\nML engineer\npriya@example.org\nSkills\nPython, PyTorch\nEducation\n"
          "B.Tech, Example Institute of Technology, 2020 - 2024\nProjects\nEvalKit: machine learning evaluation tool\n")
    r = parse_cv("cv.docx", _docx(cv))
    assert "Education" not in r["interests"]


def test_cv_consecutive_single_line_jobs_are_separate_entries():
    cv = ("Arjun Sample\nData Engineer\narjun@example.com\nExperience\n"
          "Data Engineer | Riverstone Fictional Analytics | Mar 2022 - Present\n"
          "Senior Analyst, Ledgerleaf Imaginary Bank, 2019 - 2022\n"
          "Skills\nLanguages: Python, Scala; Tools: Spark, Kafka\n")
    r = parse_cv("cv.docx", _docx(cv))
    companies = [e["company"] for e in r["experience"]]
    assert companies == ["Riverstone Fictional Analytics", "Ledgerleaf Imaginary Bank"]
    assert "Spark" in r["skills"] and not any(s.startswith("Tools:") for s in r["skills"])


def test_cv_title_then_date_line_still_groups_as_one_entry():
    cv = ("Priya Fictional\nML engineer\npriya@example.org\nExperience\nML Intern at Nimbus Fictional AI\n"
          "Jun 2025 - Dec 2025\nBuilt an inference service.\nSoftware Engineer, Quillwork Imaginary\n"
          "Jan 2024 - May 2025\nWrote pipelines.\nSkills\nPython\n")
    r = parse_cv("cv.docx", _docx(cv))
    assert [e["company"] for e in r["experience"]] == ["Nimbus Fictional AI", "Quillwork Imaginary"]
    assert r["experience"][0]["period"] == "Jun 2025 - Dec 2025"
