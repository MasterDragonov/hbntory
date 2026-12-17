-- Creates (or refreshes) the read-only login used by the MCP server.
-- Idempotent: safe to run many times. Needs the tables to exist (run seed.py first).
-- Usage: scripts/create_readonly_role.sh   (passes the password in as :mcp_pw)

SELECT format('CREATE ROLE mcp_readonly LOGIN PASSWORD %L', :'mcp_pw')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcp_readonly')
\gexec

SELECT format('ALTER ROLE mcp_readonly PASSWORD %L', :'mcp_pw')
\gexec

SELECT format('GRANT CONNECT ON DATABASE %I TO mcp_readonly', current_database())
\gexec

GRANT USAGE ON SCHEMA public TO mcp_readonly;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM mcp_readonly;
GRANT SELECT ON stock, branches TO mcp_readonly;
