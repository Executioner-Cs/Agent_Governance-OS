-- Governance OS — PostgreSQL initialisation
-- This runs once when the container is first created.

-- Temporal needs its own database
CREATE DATABASE temporal OWNER governance;

-- OpenFGA can share the governance database (uses its own schema)
