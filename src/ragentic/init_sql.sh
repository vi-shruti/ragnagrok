#!/bin/bash

# Load environment variables from .env file
set -a
source .env
set +a

# Connect to PostgreSQL and create database + grant privileges
sudo -u postgres psql << EOF
-- Create database
CREATE DATABASE $DB_NAME;

-- Grant privileges on the database to root user
GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $POSTGRES_ROOT_USER;

-- Connect to the specific database
\c $DB_NAME

-- Grant schema usage and privileges
GRANT ALL PRIVILEGES ON SCHEMA public TO $POSTGRES_ROOT_USER;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO $POSTGRES_ROOT_USER;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO $POSTGRES_ROOT_USER;

-- Ensure future tables/sequences also inherit privileges
ALTER DEFAULT PRIVILEGES IN SCHEMA public
   GRANT ALL ON TABLES TO $POSTGRES_ROOT_USER;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
   GRANT ALL ON SEQUENCES TO $POSTGRES_ROOT_USER;

-- Security: Revoke CREATE from the public role (best practice)
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
EOF

echo "Database '$DB_NAME' created and privileges granted to $POSTGRES_ROOT_USER."
