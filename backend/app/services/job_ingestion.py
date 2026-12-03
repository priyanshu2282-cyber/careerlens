from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

import httpx
from sqlalchemy.orm import defer
from sqlalchemy.dialects.postgresql import insert
from app.models import Job
from app.services.job_matching import detect_skills, normalize_skill


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)


def plain_text(content):
    parser = TextParser()
    parser.feed(unescape(content or ''))
    return ' '.join(' '.join(parser.parts).split())


def parse_date(value):
    if not value:
        return None
    try:
        date = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return date if date.tzinfo else date.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def sync_board(db, board):
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}', board):
        raise ValueError('Invalid board token')
    base = f'https://boards-api.greenhouse.io/v1/boards/{board}'
    with httpx.Client(timeout=30) as client:
        response = client.get(f'{base}/jobs', params={'content': 'true'})
        response.raise_for_status()
        payload = response.json()
        posts = payload['jobs']
        if not isinstance(posts, list):
            raise ValueError('Invalid board response')
        total = payload.get('meta', {}).get('total')
        if total is not None and total != len(posts):
            raise ValueError('Incomplete board response')
    now = datetime.now(timezone.utc)
    source = f'greenhouse:{board}'
    existing = {j.external_id: j for j in db.query(Job).options(defer(Job.embedding)).filter(Job.source == source).all()}
    seen = set()
    count = 0
    for post in posts:
        external_id = str(post['id'])
        seen.add(external_id)
        title = str(post['title']).strip()[:200]
        url = post.get('absolute_url') or ''
        parsed = urlsplit(url)
        if not title or parsed.scheme != 'https' or not parsed.hostname or parsed.username:
            continue
        description = plain_text(post.get('content'))[:24000]
        location = str((post.get('location') or {}).get('name') or 'Not specified')[:200]
        skills = detect_skills(title + ' ' + description)
        values = dict(title=title, company=board, location=location, description=description,
                      skills=skills, normalized_skills=sorted({normalize_skill(s) for s in skills}), source=source, external_id=external_id, apply_url=url,
                      posted_at=parse_date(post.get('first_published')), last_verified_at=now,
                      is_active=True, employment_type='Internship' if re.search(r'\bintern(?:ship)?\b', title, re.I) else None)
        old = existing.get(external_id)
        if old is None:
            stmt = insert(Job).values(**values).on_conflict_do_nothing(index_elements=['source', 'external_id'])
            db.execute(stmt)
        else:
            if any(getattr(old, key) != values[key] for key in ('title', 'location', 'description', 'skills')):
                old.embedding = None
            for key, value in values.items():
                setattr(old, key, value)
        count += 1
    closed = 0
    for external_id, job in existing.items():
        if external_id not in seen and job.is_active:
            job.is_active = False
            closed += 1
    db.commit()
    return {'board': board, 'seen': count, 'closed': closed}
