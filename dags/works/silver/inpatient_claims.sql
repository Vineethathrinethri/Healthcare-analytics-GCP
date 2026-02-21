-- silver/inpatient_claims.sql
-- Cast dates to DATE and payment/LOS columns to proper numeric types.
-- Normalise claim_status to lowercase.
-- Deduplicates on claim_id keeping the earliest from_date record.
--
-- Placeholders: {bronze}, {silver}

CREATE OR REPLACE TABLE `{silver}.inpatient_claims` AS
SELECT
    claim_id,
    member_id,
    provider_npi,
    attending_physician_npi,
    PARSE_DATE('%Y-%m-%d', claim_from_date)    AS claim_from_date,
    PARSE_DATE('%Y-%m-%d', claim_through_date) AS claim_through_date,
    PARSE_DATE('%Y-%m-%d', discharge_date)     AS discharge_date,
    drg_code,
    diagnosis_code_1,
    diagnosis_code_2,
    diagnosis_code_3,
    procedure_code_1,
    procedure_code_2,
    SAFE_CAST(claim_payment_amount AS FLOAT64) AS claim_payment_amount,
    SAFE_CAST(length_of_stay AS INT64)         AS length_of_stay,
    LOWER(claim_status)                        AS claim_status,
    CURRENT_TIMESTAMP()                        AS _transformed_at
FROM `{bronze}.inpatient_claims_raw`
WHERE claim_id IS NOT NULL
  AND member_id IS NOT NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY claim_id ORDER BY claim_from_date) = 1
