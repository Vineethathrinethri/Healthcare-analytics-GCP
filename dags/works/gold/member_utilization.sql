-- gold/member_utilization.sql
-- Aggregates claims cost and utilisation by member demographics.
-- Groups by state, age band, plan type, and sex.
-- Includes chronic condition prevalence rates for health-risk analysis.
-- Used in Looker Studio for geo maps and demographic breakdowns.
--
-- Placeholders: {silver}, {gold}

CREATE OR REPLACE TABLE `{gold}.member_utilization` AS
WITH claim_totals AS (
    SELECT member_id, COUNT(*) AS claims, SUM(claim_payment_amount) AS cost FROM `{silver}.inpatient_claims`  GROUP BY member_id
    UNION ALL
    SELECT member_id, COUNT(*),           SUM(claim_payment_amount)             FROM `{silver}.outpatient_claims` GROUP BY member_id
    UNION ALL
    SELECT member_id, COUNT(*),           SUM(claim_payment_amount)             FROM `{silver}.carrier_claims`    GROUP BY member_id
),
member_totals AS (
    SELECT member_id, SUM(claims) AS total_claims, SUM(cost) AS total_cost
    FROM claim_totals
    GROUP BY member_id
)
SELECT
    m.state_code,
    m.age_band,
    m.plan_type,
    m.sex,
    COUNT(DISTINCT m.member_id)                                  AS total_members,
    SUM(COALESCE(mt.total_claims, 0))                            AS total_claims,
    ROUND(AVG(COALESCE(mt.total_claims, 0)), 2)                  AS avg_claims_per_member,
    ROUND(SUM(COALESCE(mt.total_cost, 0)), 2)                    AS total_paid_amount,
    ROUND(AVG(COALESCE(mt.total_cost, 0)), 2)                    AS avg_cost_per_member,
    ROUND(COUNTIF(m.diabetes_flag)      / COUNT(*), 4)           AS pct_with_diabetes,
    ROUND(COUNTIF(m.heart_failure_flag) / COUNT(*), 4)           AS pct_with_heart_failure,
    ROUND(COUNTIF(m.hypertension_flag)  / COUNT(*), 4)           AS pct_with_hypertension,
    ROUND(COUNTIF(m.copd_flag)          / COUNT(*), 4)           AS pct_with_copd,
    ROUND(COUNTIF(m.depression_flag)    / COUNT(*), 4)           AS pct_with_depression
FROM `{silver}.members` m
LEFT JOIN member_totals mt ON m.member_id = mt.member_id
GROUP BY 1, 2, 3, 4
ORDER BY total_paid_amount DESC
