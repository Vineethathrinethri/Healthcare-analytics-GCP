-- silver/providers.sql
-- Trim whitespace, normalise state_code to uppercase.
-- Deduplicates on NPI (National Provider Identifier).
--
-- Placeholders: {bronze}, {silver}

CREATE OR REPLACE TABLE `{silver}.providers` AS
SELECT
    npi,
    TRIM(provider_name) AS provider_name,
    TRIM(specialty)     AS specialty,
    TRIM(city)          AS city,
    UPPER(state_code)   AS state_code,
    zip_code,
    CURRENT_TIMESTAMP() AS _transformed_at
FROM `{bronze}.providers_raw`
WHERE npi IS NOT NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY npi ORDER BY npi) = 1
