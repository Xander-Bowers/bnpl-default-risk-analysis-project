# -*- coding: utf-8 -*-
"""Clean and validate the BNPL default-risk dataset."""

from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
df = pd.read_csv(DATA_DIR / "bnpl_default_dataset.csv")

df_clean = df.drop_duplicates().copy()

# Remove currency symbols/labels and leading/trailing spaces
cleaned_amount = (
    df_clean["order_amount"]
    .astype(str)
    .str.replace("$", "", regex=False)
    .str.replace("USD", "", regex=False)
    .str.strip()
)

# Convert to numeric; any unparseable text becomes NaN instead of crashing
df_clean["order_amount"] = pd.to_numeric(cleaned_amount, errors="coerce")

print(df_clean["order_amount"].describe())

# Check if any string values still contain USD or $
has_currency = df_clean["order_amount"].astype(str).str.contains(
    "usd|\\$", case=False, regex=True
)
print("Rows still containing USD or $:", has_currency.sum())

print(df_clean.head(15).to_string(index=False))

for col in ["signup_date", "order_date"]:
    date_values = df_clean[col].astype("string").str.strip()
    iso_dates = date_values.str.fullmatch(r"\d{4}-\d{2}-\d{2}")
    parsed_iso_dates = pd.to_datetime(date_values.where(iso_dates), format="%Y-%m-%d")
    parsed_day_first_dates = pd.to_datetime(
        date_values.where(~iso_dates), format="mixed", dayfirst=True
    )
    df_clean[col] = parsed_iso_dates.fillna(parsed_day_first_dates)

print(df_clean[["signup_date", "order_date"]].dtypes)
print(df_clean[["signup_date", "order_date"]].head())

# Clean merchant_category
df_clean["merchant_category"] = (
    df_clean["merchant_category"]
    .fillna("")
    .astype(str)
    .str.strip()
    .str.lower()
    .replace({
        "": "unknown",
        "electroincs": "electronics",
        "home/garden": "home & garden",
        "apparel": "fashion & apparel",
        "fashion": "fashion & apparel",
    })
    .str.title()
    .replace({
        "Fashion & Apparel": "Fashion & Apparel",
        "Home & Garden": "Home & Garden",
    })
)

# Clean installment_plan
df_clean["installment_plan"] = (
    df_clean["installment_plan"]
    .astype(str)
    .str.strip()
    .str.lower()
    .replace({
        "pay in 4": "pay-in-4",
        "4 installments": "pay-in-4",
        "3-pay": "pay-in-3",
    })
    .str.title()
)

print(df_clean["merchant_category"].value_counts())
print(df_clean["installment_plan"].value_counts())

# Flag anomilies and save the cleaned file
df_clean["is_negative_amount"] = df_clean["order_amount"] < 0
df_clean["is_date_anomaly"] = df_clean["order_date"] < df_clean["signup_date"]
df_clean["is_high_outlier"] = df_clean["order_amount"] > 5000

print("Negative amounts:", df_clean["is_negative_amount"].sum())
print("Date anomalies:", df_clean["is_date_anomaly"].sum())
print("High outliers (>5000):", df_clean["is_high_outlier"].sum())

output_path = DATA_DIR / "bnpl_cleaned.csv"
df_clean.to_csv(output_path, index=False)
print(f"Saved {output_path}")

