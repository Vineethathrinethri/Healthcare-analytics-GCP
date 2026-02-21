-- gold/provider_performance.sql
-- NPI-level performance metrics across all claim types.
-- Joins provider registry for name and specialty enrichment.
-- Filters out very low-volume providers (< 5 claims) to reduce noise.
-- Used in Looker Studio for provider ranking and denial rate analysis.
--
-- Placeholders: {silver}, {gold}

CREATE OR REPLACE TABLE `{gold}.provider_performance` AS
WITH all_claims AS (
    SELECT provider_npi AS npi, claim_payment_amount, claim_status, 'inpatient'  AS claim_type FROM `{silver}.inpatient_claims`
    UNION ALL
    SELECT provider_npi,        claim_payment_amount, claim_status, 'outpatient' AS claim_type FROM `{silver}.outpatient_claims`
    UNION ALL
    SELECT physician_npi,       claim_payment_amount, claim_status, 'carrier'    AS claim_type FROM `{silver}.carrier_claims`
),
stats AS (
    SELECT
        npi,
        COUNT(*)                                                              AS total_claims,
        SUM(CASE WHEN claim_status = 'paid' THEN claim_payment_amount ELSE 0 END) AS total_paid_amount,
        AVG(CASE WHEN claim_status = 'paid' THEN claim_payment_amount END)    AS avg_payment,
        ROUND(SAFE_DIVIDE(COUNTIF(claim_status = 'denied'), COUNT(*)), 4)     AS denial_rate,
        COUNTIF(claim_type = 'inpatient')                                     AS inpatient_claims,
        COUNTIF(claim_type = 'outpatient')                                    AS outpatient_claims,
        COUNTIF(claim_type = 'carrier')                                       AS carrier_claims
    FROM all_claims
    GROUP BY npi
)
SELECT
    s.npi,
    p.provider_name,
    p.specialty,
    p.city,
    p.state_code,
    s.total_claims,
    ROUND(s.total_paid_amount, 2) AS total_paid_amount,
    ROUND(s.avg_payment, 2)       AS avg_payment,
    s.denial_rate,
    s.inpatient_claims,
    s.outpatient_claims,
    s.carrier_claims
FROM stats s
LEFT JOIN `{silver}.providers` p ON s.npi = p.npi
WHERE s.total_claims >= 5
ORDER BY s.total_paid_amount DESC
