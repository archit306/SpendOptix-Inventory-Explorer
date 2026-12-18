"""OR-within, AND-between filtering and explicit audience reach arithmetic."""

from __future__ import annotations

from typing import Any

import pandas as pd


def _share_sum(distribution: dict[str, float], selections: list[str]) -> float:
    if not selections:
        return 1.0
    return min(1.0, sum(float(distribution.get(value, 0.0)) for value in selections) / 100.0)


def property_reach_share(record: dict[str, Any], filters: dict[str, Any]) -> float:
    """Multiply modeled shares for active targeting dimensions; cap the result."""
    share = 1.0
    genders = filters.get("genders", [])
    ages = filters.get("ages", [])
    incomes = filters.get("incomes", [])
    languages = filters.get("languages", [])
    geography = filters.get("geography", [])
    share *= _share_sum(record.get("gender_distribution", {}), genders)
    share *= _share_sum(record.get("age_distribution", {}), ages)
    share *= _share_sum(record.get("income_distribution", {}), incomes)
    share *= _share_sum(record.get("language_distribution", {}), languages)

    if geography:
        if "National" in geography:
            geo_share = 1.0
        else:
            geo_share = 0.0
            if "Top 8 metros" in geography:
                geo_share += float(record.get("metro_reach_pct", 0.0)) / 100.0
            states = record.get("state_geographies", [])
            selected_states = [state for state in geography if state in states]
            if selected_states:
                # State coverage is a prototype proxy, spread evenly across tagged states.
                geo_share += min(0.45, 0.45 * len(selected_states) / max(len(states), 1))
            geo_share = min(1.0, geo_share)
        share *= geo_share
    return max(0.0, min(1.0, share))


def apply_filters(frame: pd.DataFrame, filters: dict[str, Any]) -> pd.DataFrame:
    """Filter with OR across selections in each field, AND between fields."""
    result = frame.copy()
    list_columns = {
        "platforms": filters.get("platforms", []),
        "media_types": filters.get("media_types", []),
        "content_categories": filters.get("categories", []),
        "languages": filters.get("languages", []),
        "geographies": filters.get("geography", []),
        "environment_facets": filters.get("environments", []),
        "affinities": filters.get("affinities", []),
    }
    for column, selected in list_columns.items():
        if selected:
            result = result[result[column].apply(lambda values: bool(set(values).intersection(selected)))]

    floor_range = filters.get("floor_cpm_range")
    if floor_range:
        lower, upper = floor_range
        result = result[result["floor_cpm_inr"].between(lower, upper, inclusive="both")]

    if filters.get("premium_video"):
        result = result[result["premium_video_eligible"]]

    # For segment filters, only properties with a positive modeled share qualify.
    for column, selected in (
        ("gender_distribution", filters.get("genders", [])),
        ("age_distribution", filters.get("ages", [])),
        ("income_distribution", filters.get("incomes", [])),
    ):
        if selected:
            result = result[result[column].apply(lambda values: any(float(values.get(key, 0)) > 0 for key in selected))]

    result = result.reset_index(drop=True)
    if not result.empty:
        result["estimated_filtered_reach"] = result.apply(
            lambda row: max(1, round(float(row["monthly_users"]) * property_reach_share(row.to_dict(), filters))),
            axis=1,
        )
    else:
        result["estimated_filtered_reach"] = pd.Series(dtype="int64")
    return result


def explain_match(record: dict[str, Any], filters: dict[str, Any]) -> list[str]:
    """Return plain-language evidence for the currently applied filters."""
    reasons: list[str] = []
    checks = [
        ("platforms", "platforms", "Platform"),
        ("media_types", "media_types", "Media type"),
        ("environments", "environment_facets", "Environment"),
        ("categories", "content_categories", "Content category"),
        ("languages", "languages", "Language"),
        ("geography", "geographies", "Geography"),
        ("affinities", "affinities", "Affinity"),
    ]
    for filter_key, field, label in checks:
        selected = filters.get(filter_key, [])
        if selected:
            values = record.get(field, [])
            if not isinstance(values, list):
                values = [values]
            matched = sorted(set(values).intersection(selected))
            reasons.append(f"{label}: {', '.join(matched)}")
    if filters.get("genders"):
        dist = record.get("gender_distribution", {})
        reasons.append("Gender estimate: " + ", ".join(f"{x} {dist.get(x, 0):g}%" for x in filters["genders"]))
    if filters.get("ages"):
        dist = record.get("age_distribution", {})
        reasons.append("Age estimate: " + ", ".join(f"{x} {dist.get(x, 0):g}%" for x in filters["ages"]))
    if filters.get("incomes"):
        dist = record.get("income_distribution", {})
        reasons.append("Income estimate: " + ", ".join(f"{x} {dist.get(x, 0):g}%" for x in filters["incomes"]))
    if filters.get("floor_cpm_range"):
        reasons.append(f"Estimated floor CPM ₹{record['floor_cpm_inr']:g} is within the selected range")
    if filters.get("premium_video"):
        reasons.append("Premium video heuristic: OTT/CTV video-first environment")
    if not reasons:
        reasons.append("No targeting filters applied; this property is in the full source inventory.")
    return reasons
