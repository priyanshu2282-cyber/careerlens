from app.schemas.resume import AIResumeOutput
from app.services.resume import build_verified_profile


def test_unsupported_skill_rejected():

    pages = [
        {"page": 1, "text": "Skills: Python, FastAPI"}
    ]

    result = AIResumeOutput.model_validate({
        "facts": [
            {
                "category": "technical_skills",
                "value": "Python",
                "page": 1,
                "quote": "Skills: Python, FastAPI"
            },
            {
                "category": "technical_skills",
                "value": "Kubernetes",
                "page": 1,
                "quote": "Skills: Kubernetes"
            }
        ],
        "suitable_roles": ["Backend Developer"],
        "domains": ["Software Engineering"]
    })

    profile = build_verified_profile(result, pages)

    assert profile["technical_skills"] == ["Python"]
    assert profile["rejected_facts"] == 1