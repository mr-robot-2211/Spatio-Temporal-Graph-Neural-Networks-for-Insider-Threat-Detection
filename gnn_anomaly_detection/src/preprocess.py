"""
Preprocess CERT dataset into per-user time-series feature CSVs.
"""

import os
import pandas as pd
from tqdm import tqdm

RAW_DIR = "../data/cert1"  # <-- adjust if running from src/
OUTPUT_DIR = "../data/ExtractedData"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_csvs_from_dir(base_dir):
    dfs = []
    for root, _, files in os.walk(base_dir):
        for f in files:
            if f.endswith(".csv"):
                path = os.path.join(root, f)
                try:
                    df = pd.read_csv(path)
                    if len(df) > 0:
                        dfs.append((path, df))
                except Exception as e:
                    print(f"⚠️ Skipping {path}: {e}")
    return dfs


def find_user_column(df):
    for col in df.columns:
        if "user" in col.lower() or "id" in col.lower():
            return col
    return None


def find_time_column(df):
    for col in df.columns:
        if "time" in col.lower() or "date" in col.lower():
            return col
    return None


def aggregate_events(df, user_col, time_col, name):
    df = df.dropna(subset=[user_col, time_col])
    df["timestamp"] = pd.to_datetime(df[time_col], errors="coerce")
    df = df.dropna(subset=["timestamp"])
    df["timestamp"] = df["timestamp"].dt.floor("1H")  # hourly aggregation
    grouped = df.groupby([user_col, "timestamp"]).size().reset_index(name=f"{name}_count")
    grouped.rename(columns={user_col: "user_id"}, inplace=True)
    return grouped


print("📥 Loading CERT CSVs ...")
raw_data = load_csvs_from_dir(RAW_DIR)

if not raw_data:
    raise FileNotFoundError(f"No CSVs found under {RAW_DIR}")

print(f"✅ Found {len(raw_data)} CSV files")

# Process each CSV type (device/http/logon/ldap)
all_data = []
for path, df in tqdm(raw_data):
    fname = os.path.basename(path).split(".")[0].lower()
    user_col = find_user_column(df)
    time_col = find_time_column(df)

    if user_col and time_col:
        try:
            grouped = aggregate_events(df, user_col, time_col, fname)
            all_data.append(grouped)
        except Exception as e:
            print(f"⚠️ Skipping {path}: {e}")
    else:
        print(f"⚠️ Could not find user/time columns in {path}")

if not all_data:
    raise ValueError("No valid dataframes could be aggregated. Check your CSV structure!")

print(f"✅ Aggregated {len(all_data)} event types")

# Merge all into one dataframe
merged = all_data[0]
for df in all_data[1:]:
    merged = pd.merge(merged, df, on=["user_id", "timestamp"], how="outer")

merged = merged.fillna(0)
merged = merged.sort_values(["user_id", "timestamp"]).reset_index(drop=True)

os.makedirs(OUTPUT_DIR, exist_ok=True)
output_path = os.path.join(OUTPUT_DIR, "user_features.csv")
merged.to_csv(output_path, index=False)

print(f"✅ Saved extracted features to: {output_path}")
print(f"📊 Shape: {merged.shape}")
print(f"🧩 Columns: {list(merged.columns)}")
