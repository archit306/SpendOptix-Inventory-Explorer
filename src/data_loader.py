"""Load and validate the source inventory without changing the original file."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["property_name", "type", "cpm_inr", "monthly_users"]


def load_source(path: str | Path) -> pd.DataFrame:
    """Read the source CSV and normalize numeric fields while retaining rows."""
    frame = pd.read_csv(path, dtype={"property_name": "string", "type": "string"})
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
    if missing_columns:
        raise ValueError(f"Source CSV is missing required columns: {', '.join(missing_columns)}")

    frame = frame[REQUIRED_COLUMNS].copy()
    frame["property_name"] = frame["property_name"].fillna("").str.strip()
    frame["type"] = frame["type"].fillna("").str.strip()
    for column in ("cpm_inr", "monthly_users"):
        normalized = frame[column].astype("string").str.replace(",", "", regex=False).str.strip()
        frame[column] = pd.to_numeric(normalized, errors="coerce")

    if frame[REQUIRED_COLUMNS].isna().any().any():
        bad = frame[frame[REQUIRED_COLUMNS].isna().any(axis=1)]
        raise ValueError(f"Source has blank or invalid required values on rows: {list(bad.index + 2)}")
    if (frame["cpm_inr"] <= 0).any() or (frame["monthly_users"] <= 0).any():
        raise ValueError("CPM and monthly users must both be positive")
    frame["cpm_inr"] = frame["cpm_inr"].astype(float)
    frame["monthly_users"] = frame["monthly_users"].astype("int64")
    return frame
