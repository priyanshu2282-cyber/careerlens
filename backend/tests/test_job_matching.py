from app.services.job_matching import compatibility, skill_gap, detect_skills


def test_skill_gap():
    result = skill_gap(['python', 'Postgres'], ['Python', 'PostgreSQL', 'Docker'])
    assert result['matched_skills'] == ['Python', 'PostgreSQL']
    assert result['missing_skills'] == ['Docker']
    assert result['skill_coverage'] == 66.67


def test_no_skills():
    assert skill_gap(['Python'], [])['skill_coverage'] is None
    assert compatibility(0.2, None) == (80.0, 80.0)


def test_ranking():
    assert compatibility(0.1, 75) == (90.0, 84.0)


def test_skill_detection():
    assert 'Java' not in detect_skills('JavaScript and Python')
    assert 'Python' in detect_skills('JavaScript and Python')
