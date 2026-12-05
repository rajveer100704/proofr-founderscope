from app.config import MATCH_WEIGHTS
from app.matching import score_match
from app.vocabulary import extract_concepts, normalize_city

STARTUP = {"name": "Alpha", "sector": "AI Infrastructure", "stage": "Series A", "headquarters": "Bengaluru",
           "description": "GPU cloud for LLM inference and model serving, built on Kubernetes."}
FOUNDER = {"name": "F", "designation": "Co-founder & CTO", "background": "Previously led ML platform engineering."}
STRONG = {"skills": ["Python", "Kubernetes", "LLMs"], "interests": ["AI Infrastructure"],
          "experience": [{"title": "ML Intern", "description": "Built LLM inference on GPUs with Kubernetes"}],
          "projects": [{"name": "Bench", "description": "Model serving latency benchmarks on GPU"}],
          "preferred_locations": ["Bangalore"], "preferred_stages": ["Series A"]}
WEAK = {"skills": ["Figma"], "interests": ["Education"], "experience": [], "projects": [],
        "preferred_locations": ["Jaipur"], "preferred_stages": ["Seed"]}


def test_weights_sum_to_one():
    assert abs(sum(MATCH_WEIGHTS.values()) - 1.0) < 1e-9


def test_score_range_and_components():
    r = score_match(STRONG, FOUNDER, STARTUP)
    assert 0 <= r["score"] <= 100
    assert [c["key"] for c in r["components"]] == ["skills", "domain", "product", "experience", "location_role"]
    assert abs(sum(c["points"] for c in r["components"]) - r["score"]) <= 1


def test_strong_profile_beats_weak_profile():
    strong = score_match(STRONG, FOUNDER, STARTUP)["score"]
    weak = score_match(WEAK, FOUNDER, STARTUP)["score"]
    assert strong >= 80
    assert weak < 25
    assert strong > weak


def test_matched_keywords_come_from_data():
    r = score_match(STRONG, FOUNDER, STARTUP)
    assert "Kubernetes / Containers" in r["matched_keywords"]
    assert "LLMs / GenAI" in r["matched_keywords"]
    assert "AI Infrastructure" in r["components"][1]["matched"]


def test_deterministic():
    assert score_match(STRONG, FOUNDER, STARTUP) == score_match(STRONG, FOUNDER, STARTUP)


def test_location_alias_and_unknown_stage_is_neutral():
    s = dict(STARTUP, stage="Unknown")
    loc = next(c for c in score_match(STRONG, FOUNDER, s)["components"] if c["key"] == "location_role")
    # location 1.0*0.5 + stage 0.5*0.3 + role 1.0*0.2 = 0.85
    assert loc["score"] == 85


def test_custom_weights_are_normalised():
    only_skills = score_match(STRONG, FOUNDER, STARTUP, {"skills": 2, "domain": 0, "product": 0, "experience": 0,
                                                         "location_role": 0})
    assert only_skills["score"] == only_skills["components"][0]["score"]


def test_empty_profile_does_not_crash():
    r = score_match({}, FOUNDER, STARTUP)
    assert r["components"][0]["score"] == 0
    assert "limited overlap" in r["explanation"]


def test_concept_extraction_word_boundaries():
    assert "Machine Learning" not in extract_concepts("html templates")      # "ml" inside html
    assert "Go" not in extract_concepts("we go to market")
    assert "Fintech" in extract_concepts("UPI payments")


def test_city_normalisation():
    assert normalize_city("Bangalore") == "Bengaluru"
    assert normalize_city("Gurugram, Haryana") == "Delhi NCR"
    assert normalize_city("San Francisco (India offices: Noida, Bengaluru)") == "Delhi NCR"
