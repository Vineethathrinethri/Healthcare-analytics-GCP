-- silver/members.sql
-- Clean and type the raw beneficiary data.
-- Adds computed age and age_band columns for downstream analytics.
-- Deduplicates on member_id keeping the earliest birth_date record.
--
-- Placeholders: {bronze}, {silver}

CREATE OR REPLACE TABLE `{silver}.members` AS
SELECT
    member_id,
    PARSE_DATE('%Y-%m-%d', birth_date)                                    AS birth_date,
    SAFE.PARSE_DATE('%Y-%m-%d', NULLIF(death_date, ''))                   AS death_date,
    CASE sex_code WHEN '1' THEN 'M' WHEN '2' THEN 'F' ELSE 'U' END       AS sex,
    state_code,
    county_code,
    CAST(diabetes_flag      AS INT64) = 1                                 AS diabetes_flag,
    CAST(heart_failure_flag AS INT64) = 1                                 AS heart_failure_flag,
    CAST(hypertension_flag  AS INT64) = 1                                 AS hypertension_flag,
    CAST(copd_flag          AS INT64) = 1                                 AS copd_flag,
    CAST(depression_flag    AS INT64) = 1                                 AS depression_flag,
    plan_type,
    DATE_DIFF(CURRENT_DATE(), PARSE_DATE('%Y-%m-%d', birth_date), YEAR)   AS age,
    CASE
        WHEN DATE_DIFF(CURRENT_DATE(), PARSE_DATE('%Y-%m-%d', birth_date), YEAR) < 50 THEN 'Under 50'
        WHEN DATE_DIFF(CURRENT_DATE(), PARSE_DATE('%Y-%m-%d', birth_date), YEAR) < 60 THEN '50-59'
        WHEN DATE_DIFF(CURRENT_DATE(), PARSE_DATE('%Y-%m-%d', birth_date), YEAR) < 70 THEN '60-69'
        WHEN DATE_DIFF(CURRENT_DATE(), PARSE_DATE('%Y-%m-%d', birth_date), YEAR) < 80 THEN '70-79'
        ELSE '80+'
    END                                                                   AS age_band,
    CURRENT_TIMESTAMP()                                                   AS _transformed_at
FROM `{bronze}.members_raw`
WHERE member_id IS NOT NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY member_id ORDER BY birth_date) = 1
