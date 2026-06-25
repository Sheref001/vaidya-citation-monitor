from __future__ import annotations

import re

from .models import Paper

PHRASE_WEIGHTS = {
    "vaidya spacetime": 5.0,
    "vaidya metric": 5.0,
    "vaidya": 3.0,
    "israel coordinates": 5.0,
    "maximal extension": 4.0,
    "radiating black hole": 3.5,
    "null dust": 3.5,
    "dynamical black hole": 3.0,
    "trapping horizon": 3.0,
    "non-stationary spacetime": 2.5,
    "nonstationary spacetime": 2.5,
    "black hole shadow": 2.5,
    "quasinormal mode": 2.5,
}

CONTEXT_TERMS = (
    "event horizon",
    "apparent horizon",
    "photon sphere",
    "gravitational collapse",
    "mass function",
    "evaporating",
    "accreting",
)


def _contains(text: str, phrase: str) -> bool:
    singular = re.escape(phrase)
    return bool(re.search(rf"\b{singular}s?\b", text, flags=re.IGNORECASE))


def score_paper(paper: Paper) -> tuple[float, str]:
    title = paper.title.lower()
    abstract = paper.abstract.lower()
    score = 0.0
    reasons: list[str] = []

    for phrase, weight in PHRASE_WEIGHTS.items():
        title_hit = _contains(title, phrase)
        abstract_hit = _contains(abstract, phrase)
        if title_hit:
            score += weight * 1.6
            reasons.append(f'title mentions "{phrase}"')
        elif abstract_hit:
            score += weight
            reasons.append(f'abstract mentions "{phrase}"')

    context_hits = [term for term in CONTEXT_TERMS if _contains(f"{title} {abstract}", term)]
    if context_hits:
        score += min(2.0, 0.5 * len(context_hits))
        reasons.append("related context: " + ", ".join(context_hits[:4]))

    return round(score, 2), "; ".join(reasons) or "No configured phrase matched."

