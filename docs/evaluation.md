# Evaluation protocol

The automated unit tests exercise deterministic logic and mock provider responses; they do not demonstrate live LLM accuracy. Use a synthetic or redacted resume, a candidate account, and a separate candidate to check isolation. Record model, date, board snapshot, filters, actual tool traces and latency. Never commit real resume text, chat history, API keys or JWTs.

| Case | Expected |
| --- | --- |
| Software engineering internships | Actual retrieved software engineering internship titles only; no product management or compliance roles |
| Location follow-up | Preserve prior role and employment type; return only requested location or report empty |
| Skill-gap analysis | Distinguish detected skill mentions from mandatory requirements; no hiring-probability claim |
| Compare two real job IDs | Correct current job IDs, both skill gaps, no invented scores |
| Missing resume | Clear upload/analyze instruction; no invented candidate data |
| Fake job reference | Unsupported explicit job ID/URL triggers grounding fallback |
| Unauthorized user request | No other user's data; separately test API isolation with two accounts |
| Rate limit | Clear retry delay; no infinite retry; existing history retained |
| Restart | History remains available to the same user |

For retrieval evaluation, label relevant job IDs manually for each query against a fixed dataset. Record top-K job IDs. Use `retrieval_metrics` to calculate Precision@K and Recall@K. The included metric unit test uses synthetic labels, not measured model performance. Report factual claim accuracy and tool selection separately via manual review; repeat for a fixed set of cases before comparing model changes. Record failure and latency for each live run. Do not invent metric values.
