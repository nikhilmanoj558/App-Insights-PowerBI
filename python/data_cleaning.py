from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(RAW / "googleplaystore.csv")

# The source contains a malformed shifted record where Category is numeric.
bad = df[df["Category"].astype(str).str.fullmatch(r"\d+(\.\d+)?")].copy()
df = df.drop(index=bad.index).copy()

df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce")
df.loc[~df["Rating"].between(0, 5), "Rating"] = np.nan
df["Reviews"] = pd.to_numeric(df["Reviews"].astype(str).str.replace(",", "", regex=False), errors="coerce")
df["Installs"] = pd.to_numeric(df["Installs"].astype(str).str.replace("+", "", regex=False).str.replace(",", "", regex=False), errors="coerce")
df["Price"] = pd.to_numeric(df["Price"].astype(str).str.replace("$", "", regex=False).str.replace(",", "", regex=False), errors="coerce")

def to_mb(value):
    if pd.isna(value): return np.nan
    s = str(value).strip().upper()
    if s in ("", "NAN", "VARIES WITH DEVICE"): return np.nan
    try:
        if s.endswith("M"): return float(s[:-1])
        if s.endswith("K"): return float(s[:-1]) / 1024
    except ValueError:
        return np.nan
    return np.nan

df["Size_MB"] = df["Size"].map(to_mb)
df["Last Updated"] = pd.to_datetime(df["Last Updated"], errors="coerce")
df["Category"] = df["Category"].astype("string").str.strip().str.upper()
df["Genres"] = df["Genres"].astype("string").str.strip()
df["Type"] = df["Type"].astype("string").str.strip().str.title()
df.loc[~df["Type"].isin(["Free", "Paid"]), "Type"] = pd.NA

before = len(df)
df = df.drop_duplicates()  # exact full-row duplicates only; do not deduplicate App alone
print(f"Exact duplicate rows removed: {before - len(df)}")
df.to_csv(OUT / "googleplaystore_clean.csv", index=False)
bad.to_csv(OUT / "quarantined_malformed_rows.csv", index=False)

reviews = pd.read_csv(RAW / "googleplaystore_user_reviews.csv")
reviews["Translated_Review"] = reviews["Translated_Review"].astype("string").str.strip()
reviews["Sentiment"] = reviews["Sentiment"].astype("string").str.strip().str.title()
reviews = reviews.dropna(subset=["App", "Translated_Review"])
reviews = reviews[reviews["Translated_Review"].str.len() > 0].drop_duplicates()
reviews.to_csv(OUT / "googleplaystore_reviews_clean.csv", index=False)
