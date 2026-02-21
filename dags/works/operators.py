"""
works/operators.py

Factory functions for creating Airflow operators,
and a utility for loading SQL files from the works/ directory.

The DAG imports these functions instead of defining operators inline,
keeping the DAG file focused purely on orchestration.
"""

import os

from airflow.providers.google.cloud.operators.bigquery import (
    BigQueryCheckOperator,
    BigQueryInsertJobOperator,
)
from airflow.providers.google.cloud.transfers.gcs_to_bigquery import GCSToBigQueryOperator

# Absolute path to this file's directory (works/)
# Used to locate SQL files regardless of the working directory at runtime.
_WORKS_DIR = os.path.dirname(os.path.abspath(__file__))


def load_sql(relative_path: str, **kwargs) -> str:
    """
    Read a SQL file from within the works/ directory and substitute
    any {placeholder} tokens using the provided keyword arguments.

    Args:
        relative_path: Path to the SQL file relative to works/.
                       e.g. "silver/members.sql"
        **kwargs:      Tokens to substitute, e.g. bronze="proj.bronze"

    Returns:
        The SQL string with all placeholders replaced.
    """
    full_path = os.path.join(_WORKS_DIR, relative_path)
    with open(full_path, "r") as f:
        sql = f.read()
    return sql.format(**kwargs) if kwargs else sql


def make_bq_job(
    task_id: str,
    sql: str,
    project_id: str,
    location: str,
) -> BigQueryInsertJobOperator:
    """Create a BigQueryInsertJobOperator for a DDL or DML query."""
    return BigQueryInsertJobOperator(
        task_id=task_id,
        configuration={"query": {"query": sql, "useLegacySql": False}},
        project_id=project_id,
        location=location,
    )


def make_bq_check(
    task_id: str,
    sql: str,
    location: str,
) -> BigQueryCheckOperator:
    """
    Create a BigQueryCheckOperator.
    The task fails if the query returns a falsy value (e.g. COUNT(*) = 0).
    """
    return BigQueryCheckOperator(
        task_id=task_id,
        sql=sql,
        use_legacy_sql=False,
        location=location,
    )


def make_gcs_to_bq(
    task_id: str,
    bucket: str,
    source_objects: list,
    destination: str,
    schema_fields: list,
) -> GCSToBigQueryOperator:
    """
    Create a GCSToBigQueryOperator with standard WRITE_TRUNCATE settings.
    All Bronze loads use this so behaviour is consistent across tables.
    """
    return GCSToBigQueryOperator(
        task_id=task_id,
        bucket=bucket,
        source_objects=source_objects,
        destination_project_dataset_table=destination,
        schema_fields=schema_fields,
        write_disposition="WRITE_TRUNCATE",
        skip_leading_rows=1,
        allow_quoted_newlines=True,
    )
