CREATE DATABASE "ProofPoint";

CREATE TABLE IF NOT EXISTS proofpoint_job_runs (
    id BIGSERIAL PRIMARY KEY,
    job_name VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL,
    message TEXT,
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS proofpoint_user_licenses (
    id BIGSERIAL PRIMARY KEY,
    snapshot_ts TIMESTAMP NOT NULL DEFAULT NOW(),
    e_id BIGINT NOT NULL,
    licenses_count INTEGER,
    active_billed_count INTEGER,
    inactive_count INTEGER
);

CREATE TABLE IF NOT EXISTS proofpoint_products (
    id BIGSERIAL PRIMARY KEY,
    snapshot_ts TIMESTAMP NOT NULL DEFAULT NOW(),
    e_id BIGINT NOT NULL,
    product_name VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(100),
    package VARCHAR(100),
    start_date VARCHAR(50)
);