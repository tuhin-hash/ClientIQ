from app.services.ai_assistant import generate_ai_recommendation
from app.services.health_scoring import recalculate_client_health
from app.services.sentiment_nlp import analyze_feedback, analyze_lexicon_sentiment


def test_nlp_positive_and_negative_and_negation():
    pos = analyze_lexicon_sentiment("Excellent dashboard and strong ROI from campaign insights.", csat_score=5, nps_score=10)
    assert pos["sentiment_label"] == "positive"
    assert pos["sentiment_score"] > 0.3
    assert pos["category"] in ("value_roi", "product")

    neg = analyze_lexicon_sentiment("Unacceptable SLA breach and slow support response time.", csat_score=1, nps_score=1)
    assert neg["sentiment_label"] == "negative"
    assert neg["sentiment_score"] < -0.3
    assert neg["category"] == "support"

    negated = analyze_lexicon_sentiment("The reporting platform is not reliable and not responsive.", csat_score=2)
    assert negated["sentiment_label"] == "negative"

    fb = analyze_feedback("Pricing feels overpriced compared to renewal value.", csat_score=2, nps_score=4, try_ollama=False)
    assert fb["category"] == "pricing"
    assert fb["sentiment_engine"] == "nlp_lexicon"


def test_ai_deterministic_fallback_when_ollama_unavailable(db_session, seeded_users, sample_client_row, monkeypatch):
    recalculate_client_health(db_session, sample_client_row.id)
    monkeypatch.setattr("app.services.ai_assistant._try_ollama_generate", lambda *args, **kwargs: None)

    for action in ("client_summary", "health_explanation", "meeting_brief", "retention_strategy"):
        rec = generate_ai_recommendation(
            db_session, action_type=action, user=seeded_users["admin"], client_id=sample_client_row.id
        )
        assert rec.engine_used == "deterministic_fallback"
        assert rec.is_ai_generated is True
        assert "Acme MarTech Labs" in rec.response_markdown
        assert rec.verified_facts_json["company_name"] == "Acme MarTech Labs"
        assert len(rec.suggestions_json) >= 1

    # Portfolio dissatisfied scan works without client_id
    scan = generate_ai_recommendation(
        db_session, action_type="dissatisfied_scan", user=seeded_users["admin"], client_id=None
    )
    assert scan.engine_used == "deterministic_fallback"
    assert scan.client_id is None
