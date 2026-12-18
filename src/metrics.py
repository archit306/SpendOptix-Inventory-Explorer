"""Metric helpers for the Streamlit UI."""

from __future__ import annotations

import pandas as pd


def summarize(frame: pd.DataFrame, total_properties: int) -> dict[str, float | int]:
    return {
        "total_properties": int(total_properties),
        "matching_properties": int(len(frame)),
        "average_cpm": float(frame["cpm_inr"].mean()) if not frame.empty else 0.0,
        "estimated_filtered_reach": int(frame["estimated_filtered_reach"].sum()) if not frame.empty else 0,
    }


def format_reach(value: int | float) -> str:
    value = float(value)
    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:,.0f}"
