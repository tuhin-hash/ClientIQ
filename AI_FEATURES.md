# AI Features & NLP Methodology

ClientIQ pairs practical LLM integration (**Ollama `llama3.2:3b`**) with a reliable **deterministic, evidence-based fallback** so every intelligent workflow remains fast, grounded, and functional even without a running GPU or local model server.

## 1. Grounded AI Client Assistant (`backend/app/services/ai_assistant.py`)

### Supported Workflows (9 Action Modes)
1. **Client Summary**: Executive brief across MRR/ACV, health, churn risk, tickets, and sentiment.
2. **Health Score Explanation**: Itemized breakdown of the 7 weighted factor scores and triggered threshold alerts.
3. **Churn Warning Signs**: Top model-attributed churn predictors vs. portfolio medians.
4. **30-60-90 Day Retention Strategy**: Actionable stabilization, value-realization, and renewal plan.
5. **Follow-Up Action Plan**: Prioritized immediate next steps for the assigned CSM.
6. **Interaction History Summary**: Condensed overview of logged calls, QBRs, emails, and open tasks.
7. **Dissatisfied Accounts Scan**: Portfolio-wide audit across recent negative feedback entries.
8. **Meeting Preparation Brief**: Talking points, recent feedback quotes, and ticket status ahead of client calls.
9. **Custom Q&A**: Freeform questions answered strictly from the account's verified JSON record.

### Anti-Hallucination & Trust Guarantees
- **Strict Grounding Prompt**: When Ollama is reachable, only serialized PostgreSQL JSON facts are supplied with explicit instructions never to fabricate metrics, dates, quotes, or events.
- **Visual Source Distinction**: Every response displays an explicit engine badge (`Ollama · llama3.2:3b` vs. `Deterministic Fallback Engine`), an `AI-Generated Suggestion` badge, and separates **Verified Business Records** from **Suggested Next Actions**.
- **Audit Persistence**: Every generated output is stored in `ai_recommendations` with its `verified_facts_json` snapshot and `engine_used` flag.

## 2. NLP Feedback Sentiment & Categorization (`backend/app/services/sentiment_nlp.py`)
- **Primary Deterministic Engine (`nlp_lexicon`)**:
  - Weighted domain sentiment lexicon (positive/negative B2B SaaS & AdTech terms).
  - 3-token negation window (`not reliable`, `never resolved`).
  - Intensifier & diminisher scaling (`extremely slow`, `slightly delayed`).
  - Contrast clause weighting (`but`, `however`, `although` emphasize trailing sentiment).
  - Light numeric rating calibration (CSAT/NPS) while keeping text polarity dominant.
  - Multi-category classification across `product`, `support`, `pricing`, `onboarding`, `value_roi`, `reliability`, and `general`.
  - Key-phrase extraction surfacing actionable themes in the UI.
- **Optional Ollama Upgrade**: On new feedback submissions, if Ollama is running and enabled, JSON-mode classification enhances sentiment & phrase extraction, falling back seamlessly to `nlp_lexicon` on timeout or error.

## Enabling Local Ollama
```bash
ollama serve
ollama pull llama3.2:3b
```
Ensure `.env` contains:
```env
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2:3b
```
Check status live in **Settings → AI & Infrastructure Status** or `GET /api/health`.
