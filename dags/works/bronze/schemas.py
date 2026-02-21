"""
works/bronze/schemas.py

BigQuery schema field definitions for all Bronze (raw) tables.

Every field is STRING so that raw source data is preserved exactly as
received. Type enforcement happens in the Silver transformation layer.
"""

MEMBERS = [
    {"name": "member_id",          "type": "STRING", "mode": "NULLABLE"},
    {"name": "birth_date",         "type": "STRING", "mode": "NULLABLE"},
    {"name": "death_date",         "type": "STRING", "mode": "NULLABLE"},
    {"name": "sex_code",           "type": "STRING", "mode": "NULLABLE"},
    {"name": "state_code",         "type": "STRING", "mode": "NULLABLE"},
    {"name": "county_code",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "diabetes_flag",      "type": "STRING", "mode": "NULLABLE"},
    {"name": "heart_failure_flag", "type": "STRING", "mode": "NULLABLE"},
    {"name": "hypertension_flag",  "type": "STRING", "mode": "NULLABLE"},
    {"name": "copd_flag",          "type": "STRING", "mode": "NULLABLE"},
    {"name": "depression_flag",    "type": "STRING", "mode": "NULLABLE"},
    {"name": "plan_type",          "type": "STRING", "mode": "NULLABLE"},
]

PROVIDERS = [
    {"name": "npi",           "type": "STRING", "mode": "NULLABLE"},
    {"name": "provider_name", "type": "STRING", "mode": "NULLABLE"},
    {"name": "specialty",     "type": "STRING", "mode": "NULLABLE"},
    {"name": "city",          "type": "STRING", "mode": "NULLABLE"},
    {"name": "state_code",    "type": "STRING", "mode": "NULLABLE"},
    {"name": "zip_code",      "type": "STRING", "mode": "NULLABLE"},
]

INPATIENT_CLAIMS = [
    {"name": "claim_id",                "type": "STRING", "mode": "NULLABLE"},
    {"name": "member_id",               "type": "STRING", "mode": "NULLABLE"},
    {"name": "provider_npi",            "type": "STRING", "mode": "NULLABLE"},
    {"name": "attending_physician_npi", "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_from_date",         "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_through_date",      "type": "STRING", "mode": "NULLABLE"},
    {"name": "discharge_date",          "type": "STRING", "mode": "NULLABLE"},
    {"name": "drg_code",                "type": "STRING", "mode": "NULLABLE"},
    {"name": "diagnosis_code_1",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "diagnosis_code_2",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "diagnosis_code_3",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "procedure_code_1",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "procedure_code_2",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_payment_amount",    "type": "STRING", "mode": "NULLABLE"},
    {"name": "length_of_stay",          "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_status",            "type": "STRING", "mode": "NULLABLE"},
]

OUTPATIENT_CLAIMS = [
    {"name": "claim_id",                "type": "STRING", "mode": "NULLABLE"},
    {"name": "member_id",               "type": "STRING", "mode": "NULLABLE"},
    {"name": "provider_npi",            "type": "STRING", "mode": "NULLABLE"},
    {"name": "attending_physician_npi", "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_from_date",         "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_through_date",      "type": "STRING", "mode": "NULLABLE"},
    {"name": "diagnosis_code_1",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "diagnosis_code_2",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "hcpcs_code",              "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_payment_amount",    "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_status",            "type": "STRING", "mode": "NULLABLE"},
]

CARRIER_CLAIMS = [
    {"name": "claim_id",             "type": "STRING", "mode": "NULLABLE"},
    {"name": "member_id",            "type": "STRING", "mode": "NULLABLE"},
    {"name": "physician_npi",        "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_from_date",      "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_through_date",   "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_type_code",      "type": "STRING", "mode": "NULLABLE"},
    {"name": "diagnosis_code_1",     "type": "STRING", "mode": "NULLABLE"},
    {"name": "hcpcs_code",           "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_payment_amount", "type": "STRING", "mode": "NULLABLE"},
    {"name": "denial_code",          "type": "STRING", "mode": "NULLABLE"},
    {"name": "claim_status",         "type": "STRING", "mode": "NULLABLE"},
]
