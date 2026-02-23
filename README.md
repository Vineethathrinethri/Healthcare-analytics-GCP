# Healthcare Claims Analytics Pipeline on GCP

End-to-end data pipeline that ingests synthetic Medicare-style claims data
and processes it through a medallion architecture (Bronze → Silver → Gold)
in BigQuery, orchestrated by Cloud Composer, and visualized in Looker Studio.

---

## Architecture

```
Synthetic Claims Data (CMS Medicare SynPUF schema)
              |
              v
    [Cloud Storage]              ← Raw CSV landing zone
              |
              v
    [BigQuery — Bronze]          ← Raw, unmodified (all STRING types)
              |
              v
    [BigQuery — Silver]          ← Cleaned, typed, deduplicated
              |
              v
    [BigQuery — Gold]            ← Business-ready aggregates
              |
              v
    [Looker Studio]              ← Interactive dashboards

    [Cloud Composer / Airflow]   ← Orchestrates all steps on a daily schedule
```

---

## Project Structure

```
healthcare-claims-pipeline/
├── config.yaml                      # Project configuration reference
├── setup.sh                         # One-time GCP infrastructure setup
├── requirements.txt                 # Python dependencies
├── scripts/
│   └── generate_data.py             # Synthetic data generator + GCS uploader
└── dags/
    └── claims_pipeline_dag.py       # Airflow DAG (Bronze → Silver → Gold)
```

---

## BigQuery Schema

### Bronze (Raw — all STRING types)

| Table                  | Rows    | Description                        |
|------------------------|---------|------------------------------------|
| `members_raw`          | 5,000   | Beneficiary demographics           |
| `providers_raw`        | 1,000   | Provider NPI registry              |
| `inpatient_claims_raw` | 15,000  | Hospital inpatient claims          |
| `outpatient_claims_raw`| 50,000  | Outpatient facility claims         |
| `carrier_claims_raw`   | 100,000 | Physician / professional claims    |

### Silver (Cleaned and Typed)

| Table               | Key Transformations                                        |
|---------------------|------------------------------------------------------------|
| `members`           | Typed dates, boolean flags, computed age + age_band        |
| `providers`         | Trimmed strings, uppercase state, deduplicated on NPI      |
| `inpatient_claims`  | DATE and FLOAT64 casts, deduplication on claim_id          |
| `outpatient_claims` | DATE and FLOAT64 casts, deduplication on claim_id          |
| `carrier_claims`    | DATE and FLOAT64 casts, `is_denied` boolean flag           |

### Gold (Analytics-Ready)

| Table                       | Description                                          |
|-----------------------------|------------------------------------------------------|
| `monthly_claim_volume`      | Claims and payments by month and claim type          |
| `provider_performance`      | NPI-level cost, volume, and denial rate metrics      |
| `member_utilization`        | Demographics vs cost by state, age band, plan type   |
| `denial_rate_by_claim_type` | Denial trends by state, claim type, and month        |

---

## DAG Task Flow

```
load_members_bronze   ──┐
load_providers_bronze ──┤
load_inpatient_bronze ──┼──► [silver transforms x5] ──► [gold transforms x4] ──► [validations x4]
load_outpatient_bronze──┤
load_carrier_bronze   ──┘

All bronze loads run in parallel.
All silver transforms run after all bronze loads complete.
All gold transforms run after all silver transforms complete.
Validations (row count checks) run last.
```

---

## Prerequisites

- Google Cloud SDK (`gcloud`) installed and authenticated (`gcloud auth login`)
- A GCP project with billing enabled
- APIs enabled: BigQuery, Cloud Storage, Cloud Composer
- Python 3.9+

Enable APIs:
```bash
gcloud services enable bigquery.googleapis.com \
    storage.googleapis.com \
    composer.googleapis.com
```

---


