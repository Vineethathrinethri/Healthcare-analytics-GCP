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

## Setup

### 1. Edit setup.sh

Open `setup.sh` and replace `your-gcp-project-id` with your actual GCP Project ID.

### 2. Run infrastructure setup

```bash
chmod +x setup.sh
./setup.sh
```

This creates:
- GCS bucket for raw data storage
- BigQuery datasets: `bronze`, `silver`, `gold`
- Cloud Composer 2 environment (~20 minutes to provision)
- Airflow Variables: `gcp_project_id`, `gcs_raw_bucket`, `bq_location`

> **Cost note:** Cloud Composer costs ~$0.30/hour. Delete the environment
> after demoing: `gcloud composer environments delete healthcare-pipeline --location us-central1`

### 3. Generate and upload synthetic data

```bash
pip install -r requirements.txt

python scripts/generate_data.py \
    --project YOUR_PROJECT_ID \
    --bucket  healthcare-claims-raw-YOUR_PROJECT_ID
```

This generates ~170,000 records across 5 CSV files and uploads them to GCS.

### 4. Deploy the DAG to Composer

Get your Composer DAG bucket:
```bash
gcloud composer environments describe healthcare-pipeline \
    --location us-central1 \
    --format="value(config.dagGcsPrefix)"
```

Upload the DAG:
```bash
gsutil cp dags/claims_pipeline_dag.py gs://YOUR_COMPOSER_DAG_BUCKET/dags/
```

### 5. Trigger the pipeline

1. Open the Airflow UI (find the URL in GCP Console → Composer)
2. Navigate to **DAGs** → `healthcare_claims_pipeline`
3. Click the play button to trigger a manual run
4. Watch tasks progress through Bronze → Silver → Gold → Validate (~5–10 minutes)

---

## Looker Studio Dashboards

1. Go to **lookerstudio.google.com**
2. Create a new report → **Add data** → **BigQuery**
3. Select your project → `gold` dataset

### Recommended Charts

**Page 1 — Claims Overview**
- Line chart: `monthly_claim_volume` — `year_month` vs `total_claims`, broken down by `claim_type`
- Bar chart: `monthly_claim_volume` — `total_paid_amount` by month
- Scorecard tiles: total paid amount, overall denial rate, total claims

**Page 2 — Provider Analysis**
- Table: `provider_performance` — top 20 providers sorted by `total_paid_amount`
- Bar chart: average `denial_rate` by `specialty`
- Scatter plot: `total_claims` vs `avg_payment`, colored by `specialty`

**Page 3 — Member Utilization**
- Geo map: `member_utilization` — `avg_cost_per_member` by `state_code`
- Grouped bar: `avg_claims_per_member` by `age_band`, broken down by `plan_type`
- Stacked bar: `pct_with_diabetes`, `pct_with_heart_failure`, `pct_with_hypertension` by `age_band`

**Page 4 — Denial Rate Analysis**
- Line chart: `denial_rate_by_claim_type` — `denial_rate` over `year_month` by `claim_type`
- Table: denial rate by `state_code` sorted descending
- Scorecard: overall denial rate vs inpatient vs carrier vs outpatient

---

## Resume Highlights

- Built an end-to-end healthcare claims data pipeline on GCP using Cloud Composer, Cloud Storage, and BigQuery
- Implemented medallion architecture (Bronze/Silver/Gold) processing 170,000+ synthetic Medicare claims records
- Designed BigQuery data models with multi-layer SQL transformations including type casting, deduplication using window functions, and analytical aggregations across inpatient, outpatient, and carrier claims
- Orchestrated daily pipeline execution with Apache Airflow DAGs using native GCP operators (GCSToBigQueryOperator, BigQueryInsertJobOperator, BigQueryCheckOperator)
- Built Looker Studio dashboards surfacing provider performance, member utilization by demographics, and claim denial trends
