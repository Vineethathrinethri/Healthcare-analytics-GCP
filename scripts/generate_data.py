"""
Healthcare Claims Synthetic Data Generator

Generates realistic Medicare-style claims data and uploads to GCS.
Mimics the structure of CMS Medicare Synthetic PUFs (SynPUFs).

Usage:
    python scripts/generate_data.py --project YOUR_PROJECT --bucket YOUR_BUCKET

Requirements:
    pip install google-cloud-storage
"""

import random
import uuid
import csv
import os
import argparse
from datetime import date, timedelta
from google.cloud import storage

# ── REFERENCE DATA ─────────────────────────────────────────────────────────────

US_STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
]

ICD10_CODES = [
    "I10",     # Hypertension
    "E11.9",   # Type 2 Diabetes
    "J44.1",   # COPD with exacerbation
    "I50.9",   # Heart failure
    "M54.5",   # Low back pain
    "J06.9",   # Upper respiratory infection
    "F32.9",   # Major depressive disorder
    "E78.5",   # Hyperlipidemia
    "N39.0",   # Urinary tract infection
    "K21.0",   # GERD with esophagitis
    "G47.00",  # Insomnia
    "Z00.00",  # General adult exam
    "J18.9",   # Pneumonia
    "I25.10",  # Coronary artery disease
    "E03.9",   # Hypothyroidism
    "M17.11",  # Primary osteoarthritis, right knee
    "I48.91",  # Atrial fibrillation
    "G20",     # Parkinson's disease
    "C34.10",  # Lung cancer
    "I63.9",   # Cerebral infarction
    "S72.001A",# Femur fracture
]

HCPCS_CODES = [
    "99213",   # Office visit, established patient, low complexity
    "99214",   # Office visit, established patient, moderate complexity
    "99215",   # Office visit, established patient, high complexity
    "99232",   # Subsequent hospital care
    "93000",   # Electrocardiogram
    "85025",   # Complete blood count
    "80053",   # Comprehensive metabolic panel
    "71046",   # Chest X-ray, 2 views
    "45378",   # Colonoscopy
    "G0438",   # Annual wellness visit, initial
    "G0439",   # Annual wellness visit, subsequent
    "99396",   # Preventive visit, established, 40-64
    "93306",   # Echocardiography
    "27447",   # Total knee arthroplasty
    "66984",   # Cataract extraction
    "70553",   # MRI brain with contrast
    "76700",   # Abdominal ultrasound
    "43239",   # Upper GI endoscopy with biopsy
]

DRG_CODES = [
    "470",  # Major joint replacement
    "871",  # Septicemia
    "291",  # Heart failure and shock
    "392",  # Esophagitis, gastroenteritis
    "194",  # Simple pneumonia
    "638",  # Diabetes with complications
    "536",  # Hip fracture
    "460",  # Spinal fusion
    "189",  # Pulmonary edema
    "682",  # Renal failure
    "313",  # Chest pain
    "247",  # Perc cardiovascular procedure
    "377",  # GI hemorrhage
    "065",  # Intracranial hemorrhage
    "603",  # Cellulitis
    "281",  # Trauma to the skin
    "419",  # Laparoscopic cholecystectomy
    "089",  # Simple pneumonia
]

SPECIALTIES = [
    "Internal Medicine",
    "Family Medicine",
    "Cardiology",
    "Orthopedics",
    "Gastroenterology",
    "Pulmonology",
    "Oncology",
    "Emergency Medicine",
    "Neurology",
    "Psychiatry",
    "Dermatology",
    "Urology",
    "Radiology",
    "Anesthesiology",
    "Nephrology",
    "Endocrinology",
    "Rheumatology",
]

PLAN_TYPES    = ["HMO", "PPO", "EPO", "POS"]
CLAIM_TYPES   = ["71", "72", "81"]  # Lab, RTI, Medical

FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Barbara", "David", "Susan", "Richard", "Jessica", "Joseph", "Sarah",
    "Thomas", "Karen", "Charles", "Lisa", "Christopher", "Nancy", "Daniel", "Betty",
    "Matthew", "Dorothy", "Anthony", "Sandra", "Mark", "Ashley",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White",
    "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson",
]

CITIES = {
    "CA": ["Los Angeles", "San Francisco", "San Diego", "Sacramento", "Fresno"],
    "TX": ["Houston", "Dallas", "Austin", "San Antonio", "Fort Worth"],
    "NY": ["New York", "Buffalo", "Albany", "Rochester", "Syracuse"],
    "FL": ["Miami", "Orlando", "Tampa", "Jacksonville", "Fort Lauderdale"],
    "IL": ["Chicago", "Springfield", "Rockford", "Naperville", "Peoria"],
}
DEFAULT_CITIES = ["Springfield", "Greenville", "Franklin", "Clinton", "Georgetown"]

START_DATE = date(2022, 1, 1)
END_DATE   = date(2023, 12, 31)

# ── HELPERS ───────────────────────────────────────────────────────────────────

def rand_date(start=START_DATE, end=END_DATE):
    return start + timedelta(days=random.randint(0, (end - start).days))

def rand_npi():
    return str(random.randint(1_000_000_000, 9_999_999_999))

def rand_id(length=16):
    return uuid.uuid4().hex[:length].upper()

def rand_payment(low, high):
    return round(random.uniform(low, high), 2)

def claim_status(denial_prob, pending_prob):
    r = random.random()
    if r < denial_prob:
        return "denied"
    if r < denial_prob + pending_prob:
        return "pending"
    return "paid"

def chronic_flag(prob):
    return "1" if random.random() < prob else "0"

def city_for(state):
    return random.choice(CITIES.get(state, DEFAULT_CITIES))

# ── GENERATORS ────────────────────────────────────────────────────────────────

def gen_members(n):
    rows = []
    for _ in range(n):
        birth_year = random.randint(1935, 1975)
        birth_date = date(birth_year, random.randint(1, 12), random.randint(1, 28))

        death_date = ""
        if random.random() < 0.05:
            dd = rand_date(date(2022, 6, 1), date(2023, 12, 31))
            if dd > birth_date:
                death_date = dd.strftime("%Y-%m-%d")

        rows.append({
            "member_id":          rand_id(),
            "birth_date":         birth_date.strftime("%Y-%m-%d"),
            "death_date":         death_date,
            "sex_code":           random.choice(["1", "2"]),
            "state_code":         random.choice(US_STATES),
            "county_code":        str(random.randint(1, 999)).zfill(3),
            "diabetes_flag":      chronic_flag(0.25),
            "heart_failure_flag": chronic_flag(0.15),
            "hypertension_flag":  chronic_flag(0.40),
            "copd_flag":          chronic_flag(0.12),
            "depression_flag":    chronic_flag(0.18),
            "plan_type":          random.choice(PLAN_TYPES),
        })
    return rows


def gen_providers(n):
    rows = []
    for _ in range(n):
        state = random.choice(US_STATES)
        rows.append({
            "npi":           rand_npi(),
            "provider_name": f"Dr. {random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
            "specialty":     random.choice(SPECIALTIES),
            "city":          city_for(state),
            "state_code":    state,
            "zip_code":      str(random.randint(10000, 99999)),
        })
    return rows


def gen_inpatient(n, member_ids, npis):
    rows = []
    for _ in range(n):
        from_dt  = rand_date()
        los      = random.randint(1, 30)
        thru_dt  = from_dt + timedelta(days=los)
        status   = claim_status(denial_prob=0.05, pending_prob=0.03)
        payment  = rand_payment(5_000, 50_000) if status == "paid" else 0.0

        rows.append({
            "claim_id":                rand_id(12),
            "member_id":               random.choice(member_ids),
            "provider_npi":            random.choice(npis),
            "attending_physician_npi": random.choice(npis),
            "claim_from_date":         from_dt.strftime("%Y-%m-%d"),
            "claim_through_date":      thru_dt.strftime("%Y-%m-%d"),
            "discharge_date":          thru_dt.strftime("%Y-%m-%d"),
            "drg_code":                random.choice(DRG_CODES),
            "diagnosis_code_1":        random.choice(ICD10_CODES),
            "diagnosis_code_2":        random.choice(ICD10_CODES),
            "diagnosis_code_3":        random.choice(ICD10_CODES),
            "procedure_code_1":        random.choice(HCPCS_CODES),
            "procedure_code_2":        random.choice(HCPCS_CODES),
            "claim_payment_amount":    payment,
            "length_of_stay":          los,
            "claim_status":            status,
        })
    return rows


def gen_outpatient(n, member_ids, npis):
    rows = []
    for _ in range(n):
        from_dt = rand_date()
        thru_dt = from_dt + timedelta(days=random.randint(0, 1))
        status  = claim_status(denial_prob=0.10, pending_prob=0.05)
        payment = rand_payment(500, 5_000) if status == "paid" else 0.0

        rows.append({
            "claim_id":                rand_id(12),
            "member_id":               random.choice(member_ids),
            "provider_npi":            random.choice(npis),
            "attending_physician_npi": random.choice(npis),
            "claim_from_date":         from_dt.strftime("%Y-%m-%d"),
            "claim_through_date":      thru_dt.strftime("%Y-%m-%d"),
            "diagnosis_code_1":        random.choice(ICD10_CODES),
            "diagnosis_code_2":        random.choice(ICD10_CODES),
            "hcpcs_code":              random.choice(HCPCS_CODES),
            "claim_payment_amount":    payment,
            "claim_status":            status,
        })
    return rows


def gen_carrier(n, member_ids, npis):
    rows = []
    for _ in range(n):
        from_dt = rand_date()
        thru_dt = from_dt + timedelta(days=random.randint(0, 3))
        status  = claim_status(denial_prob=0.12, pending_prob=0.06)
        payment = rand_payment(50, 1_000) if status == "paid" else 0.0

        rows.append({
            "claim_id":             rand_id(12),
            "member_id":            random.choice(member_ids),
            "physician_npi":        random.choice(npis),
            "claim_from_date":      from_dt.strftime("%Y-%m-%d"),
            "claim_through_date":   thru_dt.strftime("%Y-%m-%d"),
            "claim_type_code":      random.choice(CLAIM_TYPES),
            "diagnosis_code_1":     random.choice(ICD10_CODES),
            "hcpcs_code":           random.choice(HCPCS_CODES),
            "claim_payment_amount": payment,
            "denial_code":          "1" if status == "denied" else "0",
            "claim_status":         status,
        })
    return rows

# ── I/O ───────────────────────────────────────────────────────────────────────

def write_csv(rows, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"  Saved  {len(rows):>9,} rows  →  {path}")


def upload(bucket_name, local_path, gcs_path):
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    bucket.blob(gcs_path).upload_from_filename(local_path)
    print(f"  Upload →  gs://{bucket_name}/{gcs_path}")

# ── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic healthcare claims data")
    parser.add_argument("--project",    required=True,           help="GCP Project ID")
    parser.add_argument("--bucket",     required=True,           help="GCS bucket name")
    parser.add_argument("--members",    type=int, default=5000)
    parser.add_argument("--providers",  type=int, default=1000)
    parser.add_argument("--inpatient",  type=int, default=15000)
    parser.add_argument("--outpatient", type=int, default=50000)
    parser.add_argument("--carrier",    type=int, default=100000)
    parser.add_argument("--out-dir",    default="./data")
    args = parser.parse_args()

    random.seed(42)

    print("=" * 55)
    print(" Generating synthetic healthcare claims data")
    print("=" * 55)

    print("\nGenerating members...")
    members     = gen_members(args.members)
    member_ids  = [m["member_id"] for m in members]

    print("Generating providers...")
    providers   = gen_providers(args.providers)
    npis        = [p["npi"] for p in providers]

    print("Generating inpatient claims...")
    inpatient   = gen_inpatient(args.inpatient, member_ids, npis)

    print("Generating outpatient claims...")
    outpatient  = gen_outpatient(args.outpatient, member_ids, npis)

    print("Generating carrier claims...")
    carrier     = gen_carrier(args.carrier, member_ids, npis)

    datasets = {
        f"{args.out_dir}/members/members.csv":                    members,
        f"{args.out_dir}/providers/providers.csv":                providers,
        f"{args.out_dir}/inpatient_claims/inpatient_claims.csv":  inpatient,
        f"{args.out_dir}/outpatient_claims/outpatient_claims.csv":outpatient,
        f"{args.out_dir}/carrier_claims/carrier_claims.csv":      carrier,
    }

    print("\nWriting CSV files...")
    for path, rows in datasets.items():
        write_csv(rows, path)

    gcs_map = {
        f"{args.out_dir}/members/members.csv":                     "raw/members/members.csv",
        f"{args.out_dir}/providers/providers.csv":                 "raw/providers/providers.csv",
        f"{args.out_dir}/inpatient_claims/inpatient_claims.csv":   "raw/inpatient_claims/inpatient_claims.csv",
        f"{args.out_dir}/outpatient_claims/outpatient_claims.csv": "raw/outpatient_claims/outpatient_claims.csv",
        f"{args.out_dir}/carrier_claims/carrier_claims.csv":       "raw/carrier_claims/carrier_claims.csv",
    }

    print(f"\nUploading to gs://{args.bucket}...")
    for local, remote in gcs_map.items():
        upload(args.bucket, local, remote)

    total = args.members + args.providers + args.inpatient + args.outpatient + args.carrier
    print(f"\nDone. {total:,} total records generated and uploaded.")


if __name__ == "__main__":
    main()
