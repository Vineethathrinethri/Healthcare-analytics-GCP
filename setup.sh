#!/bin/bash
# ==============================================================
# Healthcare Claims Pipeline — GCP Infrastructure Setup
# ==============================================================
# Run this ONCE before deploying the pipeline.
# Edit the variables below to match your GCP project.
# ==============================================================

set -e

PROJECT_ID="your-gcp-project-id"        # <-- Replace this
REGION="us-central1"
RAW_BUCKET="healthcare-claims-raw-${PROJECT_ID}"
COMPOSER_ENV="healthcare-pipeline"

echo "========================================"
echo " Healthcare Claims Pipeline — Setup"
echo "========================================"
echo "Project  : $PROJECT_ID"
echo "Region   : $REGION"
echo "Bucket   : $RAW_BUCKET"
echo "Composer : $COMPOSER_ENV"
echo ""

# --- Set GCP project ---
gcloud config set project $PROJECT_ID

# --- Cloud Storage ---
echo "[1/4] Creating GCS bucket..."
gsutil mb -p $PROJECT_ID -l $REGION gs://$RAW_BUCKET/ 2>/dev/null \
    || echo "  Bucket already exists, skipping."

# Create folder placeholders
for folder in members providers inpatient_claims outpatient_claims carrier_claims; do
    gsutil -q cp /dev/null gs://$RAW_BUCKET/raw/$folder/.keep
done
echo "  Done: gs://$RAW_BUCKET"

# --- BigQuery Datasets ---
echo ""
echo "[2/4] Creating BigQuery datasets..."
bq --location=US mk --dataset --description="Raw ingested data"          ${PROJECT_ID}:bronze   2>/dev/null || echo "  bronze dataset already exists"
bq --location=US mk --dataset --description="Cleaned and typed data"     ${PROJECT_ID}:silver   2>/dev/null || echo "  silver dataset already exists"
bq --location=US mk --dataset --description="Business-ready aggregates"  ${PROJECT_ID}:gold     2>/dev/null || echo "  gold dataset already exists"
echo "  Done: bronze, silver, gold"

# --- Cloud Composer ---
echo ""
echo "[3/4] Creating Cloud Composer environment (~20 minutes)..."
gcloud composer environments create $COMPOSER_ENV \
    --location $REGION \
    --image-version composer-2-airflow-2 \
    --machine-type n1-standard-2 2>/dev/null \
    || echo "  Composer environment already exists, skipping."

# --- Airflow Variables ---
echo ""
echo "[4/4] Setting Airflow Variables..."
gcloud composer environments run $COMPOSER_ENV --location $REGION \
    variables -- set gcp_project_id $PROJECT_ID

gcloud composer environments run $COMPOSER_ENV --location $REGION \
    variables -- set gcs_raw_bucket $RAW_BUCKET

gcloud composer environments run $COMPOSER_ENV --location $REGION \
    variables -- set bq_location US

# --- Print next steps ---
COMPOSER_DAG_BUCKET=$(gcloud composer environments describe $COMPOSER_ENV \
    --location $REGION \
    --format="value(config.dagGcsPrefix)")

echo ""
echo "========================================"
echo " Setup Complete"
echo "========================================"
echo "GCS Bucket      : gs://$RAW_BUCKET"
echo "DAG Bucket      : $COMPOSER_DAG_BUCKET"
echo ""
echo "Next steps:"
echo "  1. Generate data:"
echo "     pip install -r requirements.txt"
echo "     python scripts/generate_data.py --project $PROJECT_ID --bucket $RAW_BUCKET"
echo ""
echo "  2. Deploy DAG:"
echo "     gsutil cp dags/claims_pipeline_dag.py ${COMPOSER_DAG_BUCKET}/dags/"
echo ""
echo "  3. Open Airflow UI and trigger: healthcare_claims_pipeline"
echo ""
echo "NOTE: Cloud Composer costs ~\$0.30/hr. Delete when not actively demoing:"
echo "  gcloud composer environments delete $COMPOSER_ENV --location $REGION"
