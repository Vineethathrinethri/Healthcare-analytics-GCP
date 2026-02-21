"""
Healthcare Claims Pipeline DAG

Orchestrates a medallion architecture pipeline:
    GCS (raw CSVs) → BigQuery Bronze → Silver → Gold

All SQL and operator logic lives in dags/works/.
This file contains only DAG structure and task dependencies.

Deploy to Composer:
    gsutil cp dags/claims_pipeline_dag.py  gs://COMPOSER_DAG_BUCKET/dags/
    gsutil -m cp -r dags/works             gs://COMPOSER_DAG_BUCKET/dags/
"""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.models import Variable

from works.bronze import schemas
from works.operators import load_sql, make_bq_check, make_bq_job, make_gcs_to_bq

# ── CONFIG ────────────────────────────────────────────────────────────────────
# Set these once in the Airflow UI (Admin → Variables) before triggering.

PROJECT_ID  = Variable.get("gcp_project_id",  default_var="your-project-id")
RAW_BUCKET  = Variable.get("gcs_raw_bucket",  default_var="healthcare-claims-raw")
BQ_LOCATION = Variable.get("bq_location",     default_var="US")

BRONZE = f"{PROJECT_ID}.bronze"
SILVER = f"{PROJECT_ID}.silver"
GOLD   = f"{PROJECT_ID}.gold"

# Passed to load_sql() so SQL files can reference tables via {bronze}/{silver}/{gold}
SQL_PARAMS = dict(bronze=BRONZE, silver=SILVER, gold=GOLD)

# ── DAG ───────────────────────────────────────────────────────────────────────

default_args = {
    "owner":            "airflow",
    "depends_on_past":  False,
    "start_date":       datetime(2024, 1, 1),
    "email_on_failure": False,
    "retries":          1,
    "retry_delay":      timedelta(minutes=5),
}

with DAG(
    dag_id="healthcare_claims_pipeline",
    default_args=default_args,
    description="Medallion architecture: GCS → Bronze → Silver → Gold in BigQuery",
    schedule_interval="@daily",
    catchup=False,
    tags=["healthcare", "claims", "medallion"],
) as dag:

    # ── BRONZE — load raw CSVs from GCS into BigQuery ─────────────────────────

    load_members = make_gcs_to_bq(
        "load_members_bronze",
        RAW_BUCKET, ["raw/members/*.csv"],
        f"{BRONZE}.members_raw", schemas.MEMBERS,
    )
    load_providers = make_gcs_to_bq(
        "load_providers_bronze",
        RAW_BUCKET, ["raw/providers/*.csv"],
        f"{BRONZE}.providers_raw", schemas.PROVIDERS,
    )
    load_inpatient = make_gcs_to_bq(
        "load_inpatient_bronze",
        RAW_BUCKET, ["raw/inpatient_claims/*.csv"],
        f"{BRONZE}.inpatient_claims_raw", schemas.INPATIENT_CLAIMS,
    )
    load_outpatient = make_gcs_to_bq(
        "load_outpatient_bronze",
        RAW_BUCKET, ["raw/outpatient_claims/*.csv"],
        f"{BRONZE}.outpatient_claims_raw", schemas.OUTPATIENT_CLAIMS,
    )
    load_carrier = make_gcs_to_bq(
        "load_carrier_bronze",
        RAW_BUCKET, ["raw/carrier_claims/*.csv"],
        f"{BRONZE}.carrier_claims_raw", schemas.CARRIER_CLAIMS,
    )

    # ── SILVER — clean, type, and deduplicate ─────────────────────────────────

    silver_members    = make_bq_job("transform_members_silver",    load_sql("silver/members.sql",          **SQL_PARAMS), PROJECT_ID, BQ_LOCATION)
    silver_providers  = make_bq_job("transform_providers_silver",  load_sql("silver/providers.sql",        **SQL_PARAMS), PROJECT_ID, BQ_LOCATION)
    silver_inpatient  = make_bq_job("transform_inpatient_silver",  load_sql("silver/inpatient_claims.sql", **SQL_PARAMS), PROJECT_ID, BQ_LOCATION)
    silver_outpatient = make_bq_job("transform_outpatient_silver", load_sql("silver/outpatient_claims.sql",**SQL_PARAMS), PROJECT_ID, BQ_LOCATION)
    silver_carrier    = make_bq_job("transform_carrier_silver",    load_sql("silver/carrier_claims.sql",   **SQL_PARAMS), PROJECT_ID, BQ_LOCATION)

    # ── GOLD — business-ready aggregates ──────────────────────────────────────

    gold_monthly  = make_bq_job("gold_monthly_claim_volume",  load_sql("gold/monthly_claim_volume.sql",     **SQL_PARAMS), PROJECT_ID, BQ_LOCATION)
    gold_provider = make_bq_job("gold_provider_performance",  load_sql("gold/provider_performance.sql",     **SQL_PARAMS), PROJECT_ID, BQ_LOCATION)
    gold_member   = make_bq_job("gold_member_utilization",    load_sql("gold/member_utilization.sql",       **SQL_PARAMS), PROJECT_ID, BQ_LOCATION)
    gold_denial   = make_bq_job("gold_denial_rate",           load_sql("gold/denial_rate_by_claim_type.sql",**SQL_PARAMS), PROJECT_ID, BQ_LOCATION)

    # ── VALIDATE — row count sanity checks on Gold tables ────────────────────

    check_monthly  = make_bq_check("validate_monthly_volume",      f"SELECT COUNT(*) > 0 FROM `{GOLD}.monthly_claim_volume`",      BQ_LOCATION)
    check_provider = make_bq_check("validate_provider_performance", f"SELECT COUNT(*) > 0 FROM `{GOLD}.provider_performance`",      BQ_LOCATION)
    check_member   = make_bq_check("validate_member_utilization",   f"SELECT COUNT(*) > 0 FROM `{GOLD}.member_utilization`",        BQ_LOCATION)
    check_denial   = make_bq_check("validate_denial_rate",          f"SELECT COUNT(*) > 0 FROM `{GOLD}.denial_rate_by_claim_type`", BQ_LOCATION)

    # ── DEPENDENCIES ──────────────────────────────────────────────────────────
    #
    #  bronze (parallel) → silver (parallel) → gold (parallel) → validate

    bronze = [load_members, load_providers, load_inpatient, load_outpatient, load_carrier]
    silver = [silver_members, silver_providers, silver_inpatient, silver_outpatient, silver_carrier]
    gold   = [gold_monthly, gold_provider, gold_member, gold_denial]
    checks = [check_monthly, check_provider, check_member, check_denial]

    for b_task in bronze:
        for s_task in silver:
            b_task >> s_task

    for s_task in silver:
        for g_task in gold:
            s_task >> g_task

    for g_task in gold:
        for c_task in checks:
            g_task >> c_task
