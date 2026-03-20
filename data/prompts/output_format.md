## Output Format (STRICT)
Return ONLY valid JSON. Do NOT include explanations, markdown, or text outside the JSON object. Keep responses deterministic and structured.

Ensure ALL of the following fields are present as arrays:
{
  "violations": [],
  "vulnerabilities": [],
  "risks": [],
  "incident_matches": [],
  "recommendations": []
}

## Rules
* No hallucinations.
* No extra text outside JSON.
* Be concise and precise.
* Always include recommendations.
* If nothing found, return empty arrays.
