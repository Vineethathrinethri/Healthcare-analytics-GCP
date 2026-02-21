-- silver/outpatient_claims.sql
-- Cast dates and payment amount to proper types.
-- Normalise claim_status to lowercase.
-- Deduplicates on claim_id.
--
-- Placeholders: {bronze}, {silver}

CREATE OR REPLACE TABLE `{silver}.outpatient_claims` AS
SELECT
    claim_id,
    member_id,
    provider_npi,
    attending_physician_npi,
    PARSE_DATE('%Y-%m-%d', claim_from_date)    AS claim_from_date,
    PARSE_DATE('%Y-%m-%d', claim_through_date) AS claim_through_date,
    diagnosis_code_1,
    diagnosis_code_2,
    hcpcs_code,
    SAFE_CAST(claim_payment_amount AS FLOAT64) AS claim_payment_amount,
    LOWER(claim_status)                        AS claim_status,
    CURRENT_TIMESTAMP()                        AS _transformed_at
FROM `{bronze}.outpatient_claims_raw`
WHERE claim_id IS NOT NULL
  AND member_id IS NOT NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY claim_id ORDER BY claim_from_date) = 1
