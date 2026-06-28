-- =============================================================================
--  Complaint Management System — database bootstrap
-- =============================================================================
--  Creates the application role, the database, and one logical schema per
--  service (so each microservice owns its own tables while sharing one
--  PostgreSQL instance). Idempotent: safe to run more than once.
--
--  Run as a PostgreSQL superuser, e.g.:
--    psql -U postgres -h localhost -f infra/sql/01_init_database.sql
--  (or: python scripts/dev.py initdb  /  scripts/setup.ps1)
--
--  IMPORTANT: change the password below before any non-local deployment and
--  keep it in sync with POSTGRES_PASSWORD in your .env file.
-- =============================================================================

-- 1) Application login role -------------------------------------------------
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cs_app') THEN
        CREATE ROLE cs_app LOGIN PASSWORD 'cs_app_password';
    END IF;
END
$$;

-- 2) Application database (cannot run inside a transaction; \gexec handles it)
SELECT 'CREATE DATABASE complaint_system OWNER cs_app'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'complaint_system')\gexec

-- 3) Per-service schemas (run inside the application database) ---------------
\connect complaint_system

CREATE SCHEMA IF NOT EXISTS auth         AUTHORIZATION cs_app;
CREATE SCHEMA IF NOT EXISTS rag          AUTHORIZATION cs_app;
CREATE SCHEMA IF NOT EXISTS conversation AUTHORIZATION cs_app;
CREATE SCHEMA IF NOT EXISTS complaint    AUTHORIZATION cs_app;
CREATE SCHEMA IF NOT EXISTS geo          AUTHORIZATION cs_app;
CREATE SCHEMA IF NOT EXISTS notification AUTHORIZATION cs_app;

GRANT ALL ON DATABASE complaint_system TO cs_app;

\echo 'Complaint System database initialized: role=cs_app, db=complaint_system, schemas created.'
