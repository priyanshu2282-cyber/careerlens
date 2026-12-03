import re

SKILLS = ['Python', 'FastAPI', 'Flask', 'Django', 'Java', 'JavaScript', 'TypeScript', 'React',
          'Node.js', 'Go', 'Rust', 'C++', 'SQL', 'PostgreSQL', 'MySQL', 'MongoDB', 'Redis',
          'Docker', 'Kubernetes', 'AWS', 'Azure', 'GCP', 'Git', 'REST APIs', 'GraphQL',
          'LangChain', 'RAG', 'LLM', 'Embeddings', 'Vector databases', 'PyTorch', 'TensorFlow',
          'Machine Learning', 'Deep Learning', 'Linux', 'CI/CD', 'Kafka', 'Spark', 'Pandas']
ALIASES = {'postgres': 'postgresql', 'rest api': 'rest apis', 'nodejs': 'node.js',
           'large language models': 'llm', 'llms': 'llm', 'retrieval augmented generation': 'rag'}


def normalize_skill(value):
    value = ' '.join(value.casefold().strip().split())
    return ALIASES.get(value, value)


def detect_skills(text):
    return [skill for skill in SKILLS if re.search(
        r'(?<![\w])' + re.escape(skill) + r'(?![\w])', text, re.IGNORECASE)]


def skill_gap(candidate_skills, job_skills):
    candidate = {normalize_skill(s) for s in candidate_skills}
    unique = {normalize_skill(s): s for s in job_skills if s.strip()}
    matched = [s for k, s in unique.items() if k in candidate]
    missing = [s for k, s in unique.items() if k not in candidate]
    return {'matched_skills': matched, 'missing_skills': missing,
            'skill_coverage': round(100 * len(matched) / len(unique), 2) if unique else None}


def compatibility(distance, coverage):
    semantic = max(0.0, min(1.0, 1.0 - float(distance))) * 100
    score = semantic if coverage is None else 0.6 * semantic + 0.4 * coverage
    return round(semantic, 2), round(score, 2)


def job_text(job):
    return f'{job.title}\nSkills: {", ".join(job.skills or [])}\n{job.location}\n{job.description}'[:1200]
