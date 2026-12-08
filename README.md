# StriveLens

A job search app that reads your resume and finds openings by meaning, not just keywords. Built with React, FastAPI, PostgreSQL and pgvector.

**Live demo:** add your link here

## What you can do

- Upload a resume and see the skills pulled from it
- Browse listings from employer career boards
- Search jobs by meaning, so "backend role working with data" finds relevant listings even without the exact words
- See which skills a job asks for that your resume doesn't have
- Save jobs for later
- Chat with an assistant that answers from the listings it retrieves

Admins can manage listings and rebuild the search index.

## Tech stack

- **Frontend:** React
- **Backend:** FastAPI, SQLAlchemy, Alembic
- **Database:** PostgreSQL with pgvector
- **AI:** Cloudflare embeddings for search, Groq for the chat assistant

## Running it locally

You'll need Python 3.12, Node 24, and PostgreSQL with the pgvector extension.

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env        # fill in your database URL, JWT secret and API keys
python -m alembic upgrade head
python -m uvicorn app.main:app --reload

# frontend (in another terminal)
cd frontend
npm ci
npm run dev
```

To create an admin, run `python -m app.ops.create_account --role admin` from `backend`.

## Tests

```bash
cd backend && python -m pytest -q
cd frontend && npm test
```