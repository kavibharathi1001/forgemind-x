from app.services.llm import call_groq, parse_json_response, PRIMARY_MODEL


def validate_startup(startup, market, competitor, product) -> dict:
    prompt = f"""Analyze this startup deeply against the market, competitor, and product findings.

STARTUP:
{startup}

MARKET (excerpt):
{str(market)[:1200]}

COMPETITOR (excerpt):
{str(competitor)[:1000]}

PRODUCT (excerpt):
{str(product)[:1000]}

Return STRICT JSON only:
{{
  "venture_score": 0,
  "market_viability": "",
  "ai_defensibility": "",
  "risks": [],
  "strengths": [],
  "investor_attractiveness": "",
  "refinement_suggestions": []
}}

Set "venture_score" as a number from 1 to 10."""

    fallback = {
        "venture_score": 7.5,
        "market_viability": "Strong demand with clear early-adopter pain points.",
        "ai_defensibility": "Domain-specific agentic workflow and proprietary feedback loop.",
        "risks": ["Incumbent response", "Customer acquisition cost"],
        "strengths": ["Clear problem-solution fit", "Focused MVP scope"],
        "investor_attractiveness": "High potential with measurable ROI for design partners.",
        "refinement_suggestions": [],
    }

    raw = call_groq(
        messages=[
            {"role": "system", "content": "You are a world-class VC startup validator. Output valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        model=PRIMARY_MODEL,
        temperature=0.3,
        max_tokens=750,
        json_mode=True,
    )

    parsed = parse_json_response(raw, fallback)
    for key, default_val in fallback.items():
        if key not in parsed or parsed[key] is None:
            parsed[key] = default_val
    return parsed
