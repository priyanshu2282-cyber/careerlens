# CareerLens

CareerLens is a React and FastAPI career assistant with PostgreSQL and pgvector. Candidates can analyze a resume, browse employer listings, search by meaning, see skill gaps, save jobs and chat about retrieved records. Administrators manage listings and refresh the search index.

**Deploying this ZIP for the first time? Start with [the deployment guide](docs/deployment.md).** It covers an existing database upgrade, a clean Supabase demo database, Render, Vercel, CI, scheduled jobs, private backups and rollback.

## Local development

1. Use Python 3.12 and Node 24. In `backend`, create and activate your virtual environment, then run `python -m pip install -r requirements-dev.txt`.
2. Copy `backend/.env.example` to `backend/.env`. Set a PostgreSQL URL using the psycopg driver and a local JWT secret. PostgreSQL must have the vector extension package installed. Set Groq and Cloudflare credentials to exercise external AI features.
3. From `backend`, run `python -m alembic upgrade head`, then `python -m uvicorn app.main:app --reload`. The default local CORS origin is `http://localhost:5173`.
4. From `frontend`, run `npm ci` and `npm run dev`. Development registration is open by default. Create an administrator with the backend owner's CLI, `python -m app.ops.create_account --role admin`.
5. In the admin panel, seed practice jobs or sync employer boards. Index an initial batch to make listings searchable by meaning. Employer listings expire from discovery after 24 hours without verification.

## Tests

From `backend`, run `python -m pytest -q`. To exercise PostgreSQL integration tests, use a **disposable database with a name ending in `_ci`**, apply migrations, set `INTEGRATION_DATABASE=1`, and run the same command. The integration fixtures clear that disposable database. From `frontend`, run `npm test`. A production build requires an explicit HTTPS `VITE_API_URL`.

The original migrations and API routes are retained. Local development accepts ordinary resume PDFs. The hosted portfolio configuration uses individually assigned accounts and the downloadable synthetic resume.
