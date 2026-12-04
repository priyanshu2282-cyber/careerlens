-- Run after migrations as owner in a dedicated Strivelens database. Set the login
-- password separately using psql's interactive \password strivelens_runtime.
BEGIN;
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='strivelens_runtime') THEN
    CREATE ROLE strivelens_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
  IF EXISTS (SELECT FROM pg_roles WHERE rolname='strivelens_runtime'
      AND (rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole)) THEN
    RAISE EXCEPTION 'Runtime role has elevated privileges';
  END IF;
END $$;
-- This script is intended for a dedicated database.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
DO $$
BEGIN
  IF EXISTS (SELECT FROM pg_namespace WHERE nspname='extensions') THEN
    GRANT USAGE ON SCHEMA extensions TO strivelens_runtime;
  END IF;
END $$;
ALTER ROLE strivelens_runtime SET search_path TO public, extensions;
GRANT USAGE ON SCHEMA public TO strivelens_runtime;
DO $$
DECLARE tbl text; client_role text;
BEGIN
  FOREACH tbl IN ARRAY ARRAY['users','jobs','resumes','saved_jobs','chat_messages','ai_usage','alembic_version'] LOOP
    EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC', tbl);
    FOREACH client_role IN ARRAY ARRAY['anon','authenticated'] LOOP
      IF EXISTS (SELECT FROM pg_roles WHERE rolname = client_role) THEN
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM %I', tbl, client_role);
      END IF;
    END LOOP;
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', tbl);
    EXECUTE format('DROP POLICY IF EXISTS strivelens_server ON public.%I', tbl);
    EXECUTE format('CREATE POLICY strivelens_server ON public.%I TO strivelens_runtime USING (true) WITH CHECK (true)', tbl);
  END LOOP;
END $$;
GRANT SELECT ON users, jobs, resumes, saved_jobs, chat_messages, ai_usage, alembic_version TO strivelens_runtime;
GRANT UPDATE (token_version), DELETE ON users TO strivelens_runtime;
GRANT INSERT (name,email,role,password_hash,preferences) ON users TO strivelens_runtime;
GRANT INSERT, UPDATE ON jobs, ai_usage TO strivelens_runtime;
GRANT INSERT, UPDATE, DELETE ON resumes TO strivelens_runtime;
GRANT INSERT, DELETE ON saved_jobs, chat_messages TO strivelens_runtime;
GRANT USAGE ON SEQUENCE users_id_seq, jobs_id_seq, resumes_id_seq, saved_jobs_id_seq, chat_messages_id_seq TO strivelens_runtime;
CREATE OR REPLACE FUNCTION public.strivelens_candidate_insert() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
  IF current_user = 'strivelens_runtime' AND NEW.role <> 'candidate' THEN
    RAISE EXCEPTION 'Runtime can only register candidates';
  END IF;
  RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS strivelens_candidate_insert ON public.users;
CREATE TRIGGER strivelens_candidate_insert BEFORE INSERT ON public.users
FOR EACH ROW EXECUTE FUNCTION public.strivelens_candidate_insert();
COMMIT;