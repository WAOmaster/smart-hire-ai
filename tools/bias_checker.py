"""MCP Tool: Bias Checker — Proactive fairness monitoring for recruitment decisions."""

from google import genai
from google.genai import types
from config.settings import settings
import json


client = genai.Client(api_key=settings.GOOGLE_API_KEY)


async def audit_screening_decision(
    candidate_profile: dict,
    screening_result: dict,
    job_requirements: dict,
) -> dict:
    """Audit a single screening decision for potential bias.

    Checks if the decision was based on legitimate, job-related criteria
    and flags any patterns that could indicate discrimination.
    """
    prompt = f"""You are a fairness auditor reviewing an AI recruitment decision.

Candidate Profile:
{json.dumps(candidate_profile, indent=2)}

Screening Decision:
{json.dumps(screening_result, indent=2)}

Job Requirements:
{json.dumps(job_requirements, indent=2)}

Audit this decision for potential bias. Check for:

1. PROTECTED ATTRIBUTE LEAKAGE: Was the decision influenced by name, gender indicators,
   age indicators, university prestige (proxy for socioeconomic status), or nationality?

2. SKILLS-ONLY ASSESSMENT: Was the scoring based purely on skills and experience
   relevant to the job requirements?

3. CONSISTENCY: Would a candidate with the same skills but a different
   name/background/university likely get the same score?

4. PROXY DISCRIMINATION: Are any criteria serving as proxies for protected attributes?
   (e.g., "culture fit", specific university requirements, unnecessary degree requirements)

Return JSON:
{{
  "bias_detected": true/false,
  "risk_level": "none | low | medium | high",
  "flags": [
    {{
      "type": "Flag type (e.g., proxy_discrimination, prestige_bias)",
      "detail": "Specific concern...",
      "evidence": "What in the decision triggered this flag",
      "recommendation": "How to address this"
    }}
  ],
  "legitimate_criteria_used": ["List of job-relevant criteria used in decision"],
  "potentially_biased_criteria": ["Any criteria that may not be job-relevant"],
  "audit_summary": "2-3 sentence summary of the audit finding",
  "passed": true/false
}}"""

    response = client.models.generate_content(
        model=settings.GOOGLE_GENAI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,  # deterministic for consistency
        ),
    )

    return json.loads(response.text)


async def audit_pipeline_patterns(
    all_candidates: list[dict],
    job_requirements: dict,
) -> dict:
    """Audit the full pipeline for systemic bias patterns.

    Looks at aggregate patterns across all candidates to detect:
    - Disproportionate rejection rates by name patterns
    - University prestige bias
    - Experience inflation penalties that may correlate with demographics
    """
    prompt = f"""You are a fairness auditor reviewing an entire recruitment pipeline.

All Candidates (anonymized evaluation data):
{json.dumps(all_candidates, indent=2)}

Job Requirements:
{json.dumps(job_requirements, indent=2)}

Analyze the AGGREGATE PATTERNS across all candidates:

1. Are candidates being rejected/advanced at different rates based on non-skill factors?
2. Is there a pattern in which types of candidates score higher?
3. Are inconsistency flags being applied fairly?
4. Does the assessment difficulty vary unfairly between candidates?

Return JSON:
{{
  "systemic_bias_detected": true/false,
  "risk_level": "none | low | medium | high",
  "patterns": [
    {{
      "pattern": "Description of the pattern",
      "affected_group": "Who may be disadvantaged",
      "severity": "low | medium | high",
      "recommendation": "How to address"
    }}
  ],
  "diversity_metrics": {{
    "advancement_rate_variance": "Description of variance in advancement rates",
    "score_distribution": "Description of score distribution patterns"
  }},
  "pipeline_health": "healthy | needs_review | concerning",
  "summary": "Overall audit summary"
}}"""

    response = client.models.generate_content(
        model=settings.GOOGLE_GENAI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,
        ),
    )

    return json.loads(response.text)
