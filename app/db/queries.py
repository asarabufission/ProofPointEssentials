CREATE_USER_LICENSES_TABLE = """
CREATE TABLE IF NOT EXISTS proofpoint_user_licenses (
    id BIGSERIAL PRIMARY KEY,
    snapshot_ts TIMESTAMP NOT NULL DEFAULT NOW(),
    e_id BIGINT NOT NULL,
    licenses_count INTEGER,
    active_billed_count INTEGER,
    inactive_count INTEGER
);
"""

CREATE_PRODUCTS_TABLE = """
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
"""

INSERT_USER_LICENSES = """
INSERT INTO proofpoint_user_licenses (
    e_id, licenses_count, active_billed_count, inactive_count
) VALUES ($1, $2, $3, $4)
"""

INSERT_PRODUCT = """
INSERT INTO proofpoint_products (
    e_id, product_name, description, status, package, start_date
) VALUES ($1, $2, $3, $4, $5, $6)
"""