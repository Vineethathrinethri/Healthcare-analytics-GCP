-- gold/monthly_claim_volume.sql
-- Aggregates claim volume and paid amounts by month and claim type.
-- Combines inpatient, outpatient, and carrier claims into a single table.
-- Used in Looker Studio for time-series and trend charts.
--
-- Placeholders: {silver}, {gold}

CREATE OR REPLACE TABLE `{gold}.monthly_claim_volume` AS
WITH inpatient AS (
    SELECT
        DATE_TRUNC(claim_from_date, MONTH)                                        AS year_month,
        'inpatient'                                                               AS claim_type,
        COUNT(*)                                                                  AS total_claims,
        SUM(CASE WHEN claim_status = 'paid' THEN claim_payment_amount ELSE 0 END) AS total_paid_amount,
        COUNTIF(claim_status = 'denied')                                          AS denied_claims
    FROM `{silver}.inpatient_claims`
    GROUP BY 1, 2
),
outpatient AS (
    SELECT
        DATE_TRUNC(claim_from_date, MONTH)                                        AS year_month,
        'outpatient'                                                              AS claim_type,
        COUNT(*)                                                                  AS total_claims,
        SUM(CASE WHEN claim_status = 'paid' THEN claim_payment_amount ELSE 0 END) AS total_paid_amount,
        COUNTIF(claim_status = 'denied')                                          AS denied_claims
    FROM `{silver}.outpatient_claims`
    GROUP BY 1, 2
),
carrier AS (
    SELECT
        DATE_TRUNC(claim_from_date, MONTH)                                        AS year_month,
        'carrier'                                                                 AS claim_type,
        COUNT(*)                                                                  AS total_claims,
        SUM(CASE WHEN claim_status = 'paid' THEN claim_payment_amount ELSE 0 END) AS total_paid_amount,
        COUNTIF(claim_status = 'denied')                                          AS denied_claims
    FROM `{silver}.carrier_claims`
    GROUP BY 1, 2
)
SELECT
    year_month,
    claim_type,
    total_claims,
    total_paid_amount,
    denied_claims,
    ROUND(SAFE_DIVIDE(total_paid_amount, total_claims), 2) AS avg_payment_per_claim,
    ROUND(SAFE_DIVIDE(denied_claims, total_claims), 4)     AS denial_rate
FROM (
    SELECT * FROM inpatient
    UNION ALL SELECT * FROM outpatient
    UNION ALL SELECT * FROM carrier
)
ORDER BY year_month, claim_type
