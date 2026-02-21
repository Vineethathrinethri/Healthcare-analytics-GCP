-- gold/denial_rate_by_claim_type.sql
-- Monthly denial rates broken down by claim type and member state.
-- Joins claims to members to obtain the state dimension.
-- Used in Looker Studio for denial trend lines and state-level heat maps.
--
-- Placeholders: {silver}, {gold}

CREATE OR REPLACE TABLE `{gold}.denial_rate_by_claim_type` AS
WITH base AS (
    SELECT
        DATE_TRUNC(c.claim_from_date, MONTH) AS year_month,
        'inpatient'                          AS claim_type,
        m.state_code,
        COUNT(*)                             AS total_claims,
        COUNTIF(c.claim_status = 'denied')   AS denied_claims
    FROM `{silver}.inpatient_claims` c
    JOIN `{silver}.members` m ON c.member_id = m.member_id
    GROUP BY 1, 2, 3

    UNION ALL

    SELECT
        DATE_TRUNC(c.claim_from_date, MONTH),
        'outpatient',
        m.state_code,
        COUNT(*),
        COUNTIF(c.claim_status = 'denied')
    FROM `{silver}.outpatient_claims` c
    JOIN `{silver}.members` m ON c.member_id = m.member_id
    GROUP BY 1, 2, 3

    UNION ALL

    SELECT
        DATE_TRUNC(c.claim_from_date, MONTH),
        'carrier',
        m.state_code,
        COUNT(*),
        COUNTIF(c.claim_status = 'denied')
    FROM `{silver}.carrier_claims` c
    JOIN `{silver}.members` m ON c.member_id = m.member_id
    GROUP BY 1, 2, 3
)
SELECT
    year_month,
    claim_type,
    state_code,
    total_claims,
    denied_claims,
    ROUND(SAFE_DIVIDE(denied_claims, total_claims), 4) AS denial_rate
FROM base
ORDER BY year_month, claim_type, state_code
