"""NLP Feedback Sentiment Analysis & Categorization Engine.

Primary deterministic pipeline uses weighted domain lexicon scoring with
negation windowing, intensifier scaling, contrast weighting ('but'), and
key-phrase extraction — ensuring fast, reproducible, explainable results
even when local Ollama is offline. Optionally upgrades sentiment via Ollama.
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import get_settings

POSITIVE_WORDS: Dict[str, float] = {
    "excellent": 1.0, "outstanding": 1.0, "amazing": 0.95, "exceptional": 1.0,
    "fantastic": 0.95, "great": 0.8, "love": 0.9, "helpful": 0.7,
    "responsive": 0.75, "intuitive": 0.75, "reliable": 0.75, "smooth": 0.7,
    "seamless": 0.85, "impressive": 0.8, "value": 0.6, "roi": 0.65,
    "strong": 0.6, "fast": 0.6, "quick": 0.55, "proactive": 0.8,
    "recommend": 0.85, "happy": 0.75, "satisfied": 0.7, "clear": 0.5,
    "transparent": 0.65, "improved": 0.65, "improvement": 0.6, "effective": 0.7,
    "insightful": 0.75, "valuable": 0.75, "exceeded": 0.9, "saved": 0.65,
    "growth": 0.5, "pleased": 0.75, "easy": 0.6, "supportive": 0.75,
    "solid": 0.55, "positive": 0.6, "best": 0.85, "delighted": 0.9,
}

NEGATIVE_WORDS: Dict[str, float] = {
    "terrible": -1.0, "horrible": -1.0, "awful": -0.95, "unacceptable": -1.0,
    "frustrated": -0.85, "frustrating": -0.85, "poor": -0.8, "bad": -0.75,
    "slow": -0.65, "sluggish": -0.7, "delayed": -0.7, "delay": -0.65,
    "bug": -0.7, "bugs": -0.75, "broken": -0.9, "downtime": -0.95,
    "outage": -0.95, "crash": -0.9, "expensive": -0.6, "overpriced": -0.8,
    "confusing": -0.65, "complicated": -0.6, "difficult": -0.55, "missing": -0.55,
    "lacking": -0.65, "disappointed": -0.85, "disappointing": -0.8, "issue": -0.5,
    "issues": -0.55, "problem": -0.6, "problems": -0.65, "concern": -0.45,
    "concerned": -0.5, "risk": -0.5, "cancel": -0.95, "cancelling": -0.95,
    "churn": -0.9, "switching": -0.85, "competitor": -0.6, "unresponsive": -0.85,
    "escalate": -0.65, "escalation": -0.7, "worse": -0.8, "worst": -1.0,
    "never": -0.4, "fail": -0.75, "failed": -0.75, "error": -0.65,
    "errors": -0.7, "inaccurate": -0.75, "unclear": -0.55, "billing": -0.2,
    "breach": -0.85, "unreliable": -0.85, "painful": -0.75, "hard": -0.45,
}

NEGATIONS = {"not", "no", "never", "neither", "nor", "hardly", "barely", "without", "dont", "don't", "cant", "can't", "isnt", "isn't", "wasnt", "wasn't", "werent", "weren't"}
INTENSIFIERS = {"very": 1.35, "extremely": 1.5, "really": 1.25, "super": 1.3, "highly": 1.3, "significantly": 1.35, "too": 1.2, "quite": 1.1}
DIMINISHERS = {"slightly": 0.65, "somewhat": 0.7, "minor": 0.6, "occasionally": 0.7, "bit": 0.65}

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "support": ["support", "ticket", "response", "sla", "escalation", "helpdesk", "agent", "resolved", "csm", "team", "unresponsive"],
    "pricing": ["price", "pricing", "cost", "expensive", "overpriced", "invoice", "billing", "discount", "renewal", "budget", "fee"],
    "onboarding": ["onboarding", "setup", "training", "implementation", "rollout", "kickoff", "adoption", "getting started", "migration"],
    "reliability": ["downtime", "outage", "crash", "bug", "bugs", "error", "slow", "latency", "uptime", "sync", "broken", "stability", "performance"],
    "value_roi": ["roi", "value", "revenue", "conversion", "attribution", "campaign", "growth", "impact", "results", "savings", "roas"],
    "product": ["dashboard", "feature", "interface", "ui", "ux", "workflow", "report", "analytics", "api", "integration", "automation", "export"],
}

DOMAIN_PHRASES = [
    "response time", "sla breach", "customer support", "executive reporting",
    "attribution model", "campaign performance", "api integration", "data sync",
    "onboarding process", "pricing model", "renewal value", "account manager",
    "qbr review", "dashboard load", "feature request", "product roadmap",
    "billing discrepancy", "roi tracking", "user adoption", "downtime incident",
]


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z0-9']+", text.lower())


def classify_category(text: str) -> str:
    lower = text.lower()
    tokens = set(_tokenize(text))
    scores: Dict[str, int] = {}
    for cat, keywords in CATEGORY_KEYWORDS.items():
        s = 0
        for kw in keywords:
            if " " in kw:
                if kw in lower:
                    s += 2
            elif kw in tokens:
                s += 1
        scores[cat] = s
    best_cat, best_score = max(scores.items(), key=lambda x: x[1])
    return best_cat if best_score > 0 else "general"


def extract_key_phrases(text: str, max_phrases: int = 5) -> List[str]:
    lower = text.lower()
    found: List[str] = []
    for phrase in DOMAIN_PHRASES:
        if phrase in lower and phrase not in found:
            found.append(phrase)
    if len(found) < max_phrases:
        tokens = _tokenize(text)
        for tok in tokens:
            if (tok in POSITIVE_WORDS or tok in NEGATIVE_WORDS) and abs(
                POSITIVE_WORDS.get(tok, NEGATIVE_WORDS.get(tok, 0.0))
            ) >= 0.65:
                if tok not in found:
                    found.append(tok)
            if len(found) >= max_phrases:
                break
    return found[:max_phrases]


def analyze_lexicon_sentiment(
    comment: str,
    csat_score: Optional[int] = None,
    nps_score: Optional[int] = None,
) -> Dict[str, Any]:
    tokens = _tokenize(comment)
    # Split clauses around 'but'/'however'/'although' and weight trailing clause higher
    clause_multiplier = 1.0
    weighted_sum = 0.0
    matched_count = 0

    for i, tok in enumerate(tokens):
        if tok in ("but", "however", "although", "yet"):
            clause_multiplier = 1.35
            continue

        val = POSITIVE_WORDS.get(tok, NEGATIVE_WORDS.get(tok, 0.0))
        if val == 0.0:
            continue

        # Negation window of previous 3 tokens
        window = tokens[max(0, i - 3):i]
        if any(w in NEGATIONS for w in window):
            val *= -0.85

        # Intensifier / diminisher check in previous 2 tokens
        for w in tokens[max(0, i - 2):i]:
            if w in INTENSIFIERS:
                val *= INTENSIFIERS[w]
            elif w in DIMINISHERS:
                val *= DIMINISHERS[w]

        weighted_sum += val * clause_multiplier
        matched_count += 1

    text_score = (weighted_sum / max(matched_count, 1)) if matched_count else 0.0
    text_score = max(-1.0, min(1.0, text_score))

    # Lightly calibrate with explicit numeric rating when provided (keeps text dominant)
    rating_signals: List[float] = []
    if csat_score is not None:
        rating_signals.append((csat_score - 3.0) / 2.0)  # 1->-1, 3->0, 5->+1
    if nps_score is not None:
        rating_signals.append((nps_score - 6.0) / 4.0)  # clamped later

    if rating_signals:
        avg_rating = max(-1.0, min(1.0, sum(rating_signals) / len(rating_signals)))
        final_score = (0.68 * text_score + 0.32 * avg_rating) if matched_count else avg_rating
    else:
        final_score = text_score

    final_score = round(max(-1.0, min(1.0, final_score)), 3)
    if final_score >= 0.18:
        label = "positive"
    elif final_score <= -0.18:
        label = "negative"
    else:
        label = "neutral"

    return {
        "sentiment_label": label,
        "sentiment_score": final_score,
        "category": classify_category(comment),
        "key_phrases": extract_key_phrases(comment),
        "sentiment_engine": "nlp_lexicon",
    }


def analyze_feedback(
    comment: str,
    csat_score: Optional[int] = None,
    nps_score: Optional[int] = None,
    try_ollama: bool = False,
) -> Dict[str, Any]:
    """Analyze feedback text using deterministic NLP lexicon, optionally enhanced by Ollama."""
    baseline = analyze_lexicon_sentiment(comment, csat_score=csat_score, nps_score=nps_score)
    if not try_ollama:
        return baseline

    settings = get_settings()
    if not settings.ollama_enabled:
        return baseline

    prompt = (
        "Classify this B2B client feedback strictly as JSON with keys: "
        'sentiment_label ("positive"|"neutral"|"negative"), '
        "sentiment_score (float -1 to 1), "
        'category ("product"|"support"|"pricing"|"onboarding"|"value_roi"|"reliability"|"general"), '
        "key_phrases (list of max 4 short strings). "
        f'Feedback: "{comment}"'
    )
    try:
        with httpx.Client(timeout=min(settings.ollama_timeout_seconds, 6)) as client:
            resp = client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/generate",
                json={"model": settings.ollama_model, "prompt": prompt, "stream": False, "format": "json"},
            )
            if resp.status_code == 200:
                raw = resp.json().get("response", "{}")
                parsed = json.loads(raw)
                label = parsed.get("sentiment_label")
                score = float(parsed.get("sentiment_score", baseline["sentiment_score"]))
                cat = parsed.get("category")
                if label in ("positive", "neutral", "negative") and cat in (
                    "product", "support", "pricing", "onboarding", "value_roi", "reliability", "general"
                ):
                    return {
                        "sentiment_label": label,
                        "sentiment_score": round(max(-1.0, min(1.0, score)), 3),
                        "category": cat,
                        "key_phrases": (parsed.get("key_phrases") or baseline["key_phrases"])[:5],
                        "sentiment_engine": "ollama",
                    }
    except Exception:
        pass
    return baseline
