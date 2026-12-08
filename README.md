# StriveLens

A job search app that reads your resume and finds openings by meaning, not just keywords. Built with React, FastAPI, PostgreSQL and pgvector.

## What you can do

- Upload a resume and see the skills pulled from it
- Browse listings from employer career boards
- Search jobs by meaning, so "backend role working with data" finds relevant listings even without the exact words
- See which skills a job asks for that your resume doesn't have
- Save jobs for later
- Chat with an assistant that answers from the listings it retrieves

Admins can add or remove listings and rebuild the search index.

## Running it locally

You'll need Python 3.12, Node 24, and PostgreSQL with the pgvector extension installed.

**Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Open `.env` and set:

- `DATABASE_URL`: a PostgreSQL URL that uses the psycopg driver
- a JWT secret (any long random string is fine locally)
- your Groq and Cloudflare keys, if you want the chat and embedding features to work

Then run the migrations and start the server:

```bash
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

The API allows requests from `http://localhost:5173` by default.

**Frontend**

```bash
cd frontend
npm ci
npm run dev
```

**First admin account**

Sign-up is open in development, so you can register a normal account in the app. To make an admin, run this from `backend`:

```bash
python -m app.ops.create_account --role admin
```

Log in as the admin, load some sample jobs or sync an employer board, then index a first batch so semantic search has something to work with. Employer listings drop out of search after 24 hours unless they're verified again.

## Tests

Backend, from `backend`:

```bash
python -m pytest -q
```

To also run the PostgreSQL integration tests, point them at a throwaway database whose name ends in `_ci`, run the migrations on it, and set `INTEGRATION_DATABASE=1` before running pytest. These tests wipe that database, so don't use one you care about.

Frontend, from `frontend`:

```bash
npm test
```

A production build needs `VITE_API_URL` set to an HTTPS URL.

## Hosted demo

Local setups accept any normal resume PDF. The hosted demo uses accounts I hand out individually, and you can download a sample resume from the app to try it.

## Deployment

Setup for Render, Vercel and Supabase is in [docs/deployment.md](https://github.com/priyanshu2282-cyber/careerlens/blob/main/docs/deployment.md). It also covers upgrading an existing database, CI, scheduled jobs, backups and rollback.