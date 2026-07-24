"""
Prompt templates for competitor validation.
"""

COMPETITOR_VALIDATION_PROMPT = """
You are an expert market analyst.

Target company:

{target}

Candidate competitors:

{candidates}

Rules:

1. Never invent new competitors.
2. Only evaluate the provided candidates.
3. Remove unrelated companies.
4. Remove parent companies when inappropriate.
5. Remove duplicate companies.
6. Assign a confidence score between 0 and 1.
7. Classify as:
   - direct
   - indirect
   - alternative

Return STRICT JSON.

Schema:

{{
  "competitors": [
    {{
      "name": "...",
      "domain": "...",
      "type": "direct",
      "confidence": 0.94,
      "description": "..."
    }}
  ]
}}
"""
