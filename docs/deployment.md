# CareerLens deployment guide

Use a dedicated Supabase demo database, one Render web service with one Uvicorn worker, and a Vercel frontend. The ZIP contains the application, migrations and release workflows. Your provider accounts supply the credentials, public URLs, release approvals and external monitoring destinations.

## 1. Bring the update into your existing repository

Create a branch from your current working version and unpack the project contents into it, including `.github`. Preserve your local `.env`, certificates and Git history. Compare the diff against your current checkout if you have newer work than the uploaded snapshot. The source ZIP had two Alembic revisions, ending at `0e8416c43227`. Run `python -m alembic current` against the intended database before the upgrade. A database on a different migration history needs reconciliation. Stamping it to head can hide missing schema.

## 2. Prepare Supabase

1. Reserve a clean demo database or a copy that contains synthetic data. Existing resumes, chats and jobs are deliberately preserved by the migrations. The sample-file restriction applies to new uploads. A database copied from personal development can already contain personal data.
2. Get the **session pooler** connection settings, the database CA certificate and a migration-owner credential. Use session pooling or a direct connection. The maintenance lock holds a PostgreSQL session across commits.
3. Set the owner's `DATABASE_URL` locally in `backend/.env`. Use `postgresql+psycopg://USER:PASSWORD@HOST:PORT/DB?sslmode=verify-full`. Percent-encode the username/password components when needed. Set `PGSSLROOTCERT` to the CA file or supply an encoded `sslrootcert` query parameter. The host must match the provider certificate. Keep database secrets outside Git.
4. For an existing database, export a pre-upgrade backup first and confirm you can restore it. For a new empty database, make the first backup after provisioning. The migration owner must be able to enable the vector extension. When Supabase has installed vector in `extensions`, include that schema in the owner's search path.
5. From `backend`, run the following in order.

```shell
python -m pip install -r requirements-dev.txt
python -m alembic current
python -m alembic upgrade head
python -m alembic check
python -m app.ops.create_account --role admin
python -m app.ops.create_account --role candidate
```

Use a separate candidate account per reviewer. Both account commands prompt for a password privately. The CLI refuses to promote or overwrite an existing account.

6. As database owner, execute `ops/runtime-role.sql` **after migrations**. From psql use `\i /path/to/ops/runtime-role.sql` and `\password careerlens_runtime`. Reapply the grants after subsequent migrations and after restores. The runtime role can serve application traffic. Migrations, manual role changes and admin creation use the owner. The script enables RLS, revokes default client table access and permits the backend role to access application records. User-to-user authorization is enforced by the API. The script also revokes PUBLIC schema creation and is intended for a dedicated database.
7. Build a second connection URL for `careerlens_runtime` using the pooler's format for that custom role. Use this URL only for the running web service. Save an initial encrypted backup. Never submit real secrets to issue trackers or commit them to the repository.

## 3. Configure the hosts

| Service | Setting | Value |
|---|---|---|
| Render | Blueprint and branch | Repository-root `render.yaml`, `main` |
| Render | Root and runtime | `backend`, Python 3.12.16 in the Blueprint and `.python-version` |
| Render | Build | `python -m pip install -r requirements.txt` |
| Render | Listen and health | Blueprint binds to `0.0.0.0:$PORT` and checks `/ready` |
| Vercel | Root, framework and runtime | `frontend`, Vite, Node 24.x |
| Vercel | Install, build and output | `npm ci`, `npm run build`, `dist` |
| Vercel | Production environment | `VITE_API_URL=https://<actual-backend-host>` |

Create or reserve the two project names, then copy their actual assigned hostnames. Import the Blueprint on Render. Mount the Supabase CA as a Render secret file and set `PGSSLROOTCERT` to its mounted absolute path. Set the following on the backend.

| Setting | Portfolio deployment |
|---|---|
| `DATABASE_URL` | Runtime role, verified TLS and the session pooler |
| `FRONTEND_ORIGIN` | Exact Vercel HTTPS origin without trailing slash |
| `ALLOWED_HOSTS` | Exact Render hostname, plus any active custom backend hostname, comma-separated |
| `APP_ENV` | `production` or `staging` |
| `JWT_SECRET_KEY`, `MAINTENANCE_TOKEN` | Blueprint-generated independent secrets |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` in the Blueprint |
| `ALLOW_REGISTRATION`, `SYNTHETIC_RESUMES_ONLY` | `false` and `true` |
| `GROQ_API_KEY`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | Backend-only credentials. Grant only the required Workers AI access |
| `LLM_PROVIDER` | `groq` by default. `grok` also requires `GROK_API_KEY` and a supported `GROK_MODEL`. Chat uses Groq in either configuration |
| `GROQ_MODEL`, `GREENHOUSE_BOARDS` | Select a model enabled for your account and employer boards relevant to your demo |
| `AI_ENABLED` | Set `false` to pause new external AI requests while preserving keyword search, saved jobs and account functions |
| `AI_DAILY_TOKEN_BUDGET`, `AI_USER_DAILY_BUDGET` | Defaults of 300,000 global and 100,000 per actor. Set based on your provider allowance |
| `MAX_CONCURRENT_AI_REQUESTS`, `AI_DEADLINE_SECONDS` | Defaults of one and 100 seconds. Provider calls share the deadline |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | Defaults of 4 and 2. Reserve additional connections for migrations and backup clients |

TLS terminates at the hosting edge. Verify the public redirects and certificates from a browser. Keep Uvicorn's proxy trust restricted to known infrastructure. By default, IP limits use the ASGI client address. Behind an untrusted proxy several clients can share a bucket. Verify the trusted proxy addresses before overriding `FORWARDED_ALLOW_IPS`. Account-based login throttling and authenticated-user limits also apply. Never trust an arbitrary forwarded address supplied by the client.

Deploy the Vercel frontend with its production API origin. Changing the origin requires rebuilding. Production builds reject missing, localhost and non-HTTPS API settings. Set preview deployments to a separate staging API and database. Explicitly configure the staging frontend origin there. Start with a fixed staging URL.

## 4. Gate and verify a release

- Install the workflows on GitHub. Require the backend, frontend and history scan checks in the branch protection rules. Protect the production environment and configure approval for `production-database`. The CI database is disposable and uses a pgvector image. CI runs both test suites, schema drift, the production frontend build, pip-audit, npm audit and a redacted history scan.
- For a schema change, back up the target DB and apply the reviewed revision before promoting the corresponding application. You can run the owner commands manually or run **Apply reviewed database release** on main with the verified backup identifier. Configure production-database secrets `MIGRATION_URL` and `DATABASE_CA`. The workflow is manually triggered. During schema-changing releases, pause automatic promotion on the hosts if sequencing requires it. The web process never runs migrations on startup.
- Render uses `checksPass`. Configure Vercel production promotion or branch protections on the account. Record the accepted commit SHA, migration revision and both deployment URLs in your release record.
- Set repository variables `API_ORIGIN` and `FRONTEND_ORIGIN`. Run **Verify deployed release** with the expected SHA after both deployments. It checks frontend HTML and headers, CORS, health, database readiness and the backend commit. A public endpoint and hosting accounts are required for this check.
- Sign in as each role. On the candidate account upload the sample, analyze it, search, save a job, request recommendations and start a conversation. Clear the conversation and remove the saved job. On the admin account sync and index, then inspect **Check job freshness and AI usage**. Compare retrieved employer links to their source boards. Verify model availability using a single consented sample run. Also test after a cold start, on mobile and with AI paused. Record actual URLs, data coverage and provider errors.

## 5. Job freshness, limits and monitoring

The scheduled workflow runs every six hours when `MAINTENANCE_ENABLED=true` is a GitHub **repository variable**. Add the Render `MAINTENANCE_TOKEN` as a GitHub Actions secret and `API_ORIGIN` as a repository variable. Set `INDEX_ENABLED=false` for sync-only operation. Run the workflow manually before enabling the schedule. Manual admin endpoints remain available.

Each run refreshes configured boards, then processes up to three batches of 24 jobs. Successfully committed batches survive a restart. One database session lock serializes manual and scheduled jobs. Partial failures preserve earlier snapshots for the failing boards and fail the workflow. Large initial backlogs may need several runs or a deliberate quota adjustment. Admin status reports database counts and reserved units. Listings become stale after 24 hours, even when the web service is healthy.

AI accounting reserves UTF-8 request bytes plus the maximum completion allowance and framing overhead, before each external attempt. It is a conservative application estimate across Groq/xAI and Cloudflare. The provider's billing and tokenizer can differ. The global and per-actor daily counters are atomic and persist in PostgreSQL across restarts. Failed requests that reached the provider retain their reservation. Repeated single-text embeddings use a per-actor, model-and-input cache for ten minutes. Single-process IP/user limits, cooldowns, cache and concurrency slots reset on process restart. Keep one web worker and one instance for this deployment.

Configure Actions failure notifications for sync, migration and verification workflows. Set `MONITORING_ENABLED=true` for a six-hour external smoke check. This interval provides occasional availability checks, with gaps between observations. Render logs emit request IDs, route templates, status and latency. They omit request bodies, URL queries and bearer tokens. Match a failing response's `X-Request-ID` to the backend log. Use hosting dashboards for memory/CPU, database connections/storage and provider quotas.

## 6. Backup, restore and rollback

Use a trusted Linux host with a compatible PostgreSQL client, `age` or Python with `pyrage==1.4.0`, and a private off-host backup location. Set `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGSSLROOTCERT`, `PGSSLMODE=verify-full`, a protected libpq password file, `AGE_RECIPIENT` (public recipient key) and `BACKUP_DIR`. Run `bash ops/backup.sh`. The script streams an application-table data dump directly to encryption and only publishes a file once both programs succeed. It includes sequence values and puts the Alembic revision in the filename. Keep the age private identity separate. Configure the destination's retention, for example seven daily and four weekly backups. Store credentials, host settings and release versions separately.

For periodic backups adapt `ops/backup.cron.example` on that host. Confirm it can run unattended, deliver scheduler failures to the operator, and restore a sample before relying on it. Initial target for the example daily schedule is up to 24 hours of data loss. Measure recovery time in a rehearsal. Avoid overlapping a schema migration with a backup.

**Restore to a new, empty database.** Use the revision in the filename and the matching version of this repo. As owner, install pgvector and run `python -m alembic upgrade <backup-revision>`. A data backup contains application rows and sequence values. The migration creates the schema and its Alembic version row. Stream the decrypted archive into pg_restore using the isolated target's libpq settings.

```bash
set -o pipefail
age -d -i /private/restore-identity.txt backup.dump.age | pg_restore --single-transaction --exit-on-error --no-owner --no-acl -d "$PGDATABASE"
```

Alternatively decrypt with `python ops/age_stream.py --identity-file /private/restore-identity.txt < backup.dump.age`. Reapply the runtime role SQL, configure the isolated runtime password and verify `/ready`, record counts, a login, a saved job and a sample resume. If restoring a pre-upgrade backup, apply later migrations only after checking the recovered data. These exports cover CareerLens tables. Supabase Auth, Storage, other schemas, provider secrets and other projects require their own recovery process.

For an application-only failure, pause scheduled jobs, preserve the failing commit and logs, and switch the frontend/backend to a verified compatible release. If schemas diverge, rehearse the code rollback and migration in the restored database before directing traffic there. Do not downgrade or overwrite a live database as the first response. In a credential incident, disable the affected feature, rotate the provider/runtime credential, update the relevant environments, redeploy and check usage. Rotating the JWT key invalidates all existing sessions. An owner can suspend an account by setting `users.active=false` and incrementing `token_version`.

## Scope of this release

| Audit area | Implemented in the package | Still requires the operator or a later release |
|---|---|---|
| D1–D3, builds, security and data | Pinned runtimes and locks, configuration validation, upgrade path, verified-TLS requirement, role provisioning, sample-only demo, throttles, quota reservations, bounded PDF worker, indexed skill filtering | Git history and advisory scans in CI, dedicated credentials/CA, hosted DB restore, live provider/model and job coverage verification |
| D4–D5, hosting and releases | Render and Vercel configuration, explicit CORS, health/readiness/version, CI and protected-environment migration workflow, smoke command | Create and link projects, apply protection/approval settings, verify HTTPS and record release URLs |
| D6–D7, operations | Scheduled scoped-token jobs, overlap prevention, bounded retries, caching, provider cooldowns, request logs, status, scheduled health check, encrypted backup tooling | Activate schedules, notifications and private off-host retention. Verify the real restore and host alert delivery |
| D8, acceptance | Database integration and access-control regressions, sample PDF, AI success/failure tests, account export, deletion and session revocation | Production browser acceptance, external AI quality and load testing on the actual instance; operator contact, retention and privacy review before accepting real resumes |
| D9 and later real-user operations | Single-instance portfolio configuration | MFA, email verification and automated password recovery, distributed concurrency/task queues, managed tracing, high availability, larger-scale benchmarks and independent security review |

The sample upload guard compares exact PDF bytes. Personal resume mode requires a deliberate configuration change. Best-effort contact masking in resume analysis does not remove all identifying information from chat, profiles or documents. Assign individual demo accounts and keep private data out of the portfolio database.

Platform references: [Render Blueprint settings](https://render.com/docs/blueprint-spec) · [Render health check behavior](https://render.com/docs/health-checks) · [Vercel project configuration](https://vercel.com/docs/project-configuration/vercel-json) · [Supabase connection modes and TLS](https://supabase.com/docs/guides/database/connecting-to-postgres).

## Verification performed on the delivered source

- Linux clean dependency install, PostgreSQL 16 with pgvector, clean migration and schema drift check. A populated copy at the previous head upgraded with its job and skill aliases intact.
- 26 backend tests passed, including all 19 original tests. Real API routes covered authentication, admin/candidate boundaries, saved jobs, resume isolation, chat isolation, consent, provider failure, durable reservations, bounded concurrency, CORS and session revocation. External AI traffic used deterministic provider responses.
- Five frontend API tests passed. The Vite production build succeeded with an HTTPS API origin and rejected a missing origin. The npm advisory scan reported zero findings at the time of packaging.
- Chromium exercised registration, sign-in, sample PDF upload, job save, shortlist, account export at mobile viewport size and sign-out. This used locally running web and API services.
- A restricted runtime login served candidate requests and could not directly promote a user. An age-encrypted data export was restored into a separate migrated database, including account/job counts and the identity sequence.
- Hosted release, real-provider quality and quota, full Git history, and production traffic were unavailable from this source snapshot. Both Python advisory services timed out here. The GitHub workflows include the Python advisory scan and full-history secret scan. Their status must be checked on the repository.
