-- Tool: GitHub Copilot
-- AI Contribution: 100%
-- Verification: tests/test_security.py
\getenv app_db_user APP_DB_USER
\getenv app_db_password APP_DB_PASSWORD
\getenv postgres_db POSTGRES_DB
CREATE ROLE :"app_db_user" LOGIN PASSWORD :'app_db_password' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
ALTER DATABASE :"postgres_db" OWNER TO :"app_db_user";
