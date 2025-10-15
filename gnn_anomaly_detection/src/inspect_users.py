# src/inspect_users.py
import pandas as pd
import glob
import os

CSV = "../data/ExtractedData/user_features.csv"  # produced by preprocess.py

if not os.path.exists(CSV):
    raise SystemExit(f"File not found: {CSV}. Run preprocess.py first.")

df = pd.read_csv(CSV, parse_dates=['timestamp'])
print("Total rows:", len(df))
unique_users = df['user_id'].nunique()
print("Unique users:", unique_users)

# show top users by total activity
counts = df.groupby('user_id').size().sort_values(ascending=False)
print("\nTop 20 users by row count:")
print(counts.head(20))
print("\nConsider selecting TOP_K_USERS in data_loader based on this.")
