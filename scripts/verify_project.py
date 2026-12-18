"""Run deterministic data and filter checks for the assignment deliverable."""

from __future__ import annotations

import json
import io
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data_loader import load_source
from src.filter_engine import apply_filters

DATA_DIR = ROOT / "data"
if not DATA_DIR.exists():
    DATA_DIR = ROOT / "Data"
SOURCE = DATA_DIR / "inventory.csv"
CLEANED = DATA_DIR / "cleaned_inventory.csv"
ORIGINAL = ROOT / "Data" / "SpendOptix inventory sample.csv"


def load_cleaned() -> pd.DataFrame:
    frame = pd.read_csv(CLEANED, encoding="utf-8-sig")
    for column in (
        "platforms", "media_types", "content_categories", "languages", "geographies",
        "state_geographies", "environment_facets", "affinities", "data_quality_flags", "language_distribution",
        "gender_distribution", "age_distribution", "income_distribution", "estimation_metadata",
    ):
        frame[column] = frame[column].apply(json.loads)
    frame["premium_video_eligible"] = frame["premium_video_eligible"].astype(str).str.lower().eq("true")
    return frame


def main() -> None:
    source = load_source(SOURCE)
    frame = load_cleaned()
    assert len(source) == len(frame) == 30
    assert source["property_name"].tolist() == frame["property_name"].tolist()
    assert SOURCE.read_bytes() == ORIGINAL.read_bytes(), "Source copy differs from the original CSV"
    assert set(source["type"]) == {"OTT", "CTV", "Web"}
    assert frame["floor_cpm_inr"].le(frame["cpm_inr"]).all()
    expected_metro = (frame["monthly_users"] * frame["metro_reach_pct"] / 100).round().astype("int64")
    assert frame["metro_reach_users"].eq(expected_metro).all()

    for column in ("language_distribution", "gender_distribution", "age_distribution", "income_distribution"):
        totals = frame[column].map(lambda value: round(sum(map(float, value.values())), 8))
        assert totals.eq(100).all(), f"{column} does not total 100% for every row"
    assert frame["gender_distribution"].map(lambda value: tuple(value.items())).nunique() > 1
    assert frame["income_distribution"].map(lambda value: tuple(value.items())).nunique() > 1
    for field in ("gender_distribution", "income_distribution"):
        assert all(
            record[field]["status"] == "Estimated" and record[field]["confidence"] == "Low"
            for record in frame["estimation_metadata"]
        )
    assert frame["data_quality_flags"].map(lambda flags: any("Country coverage is absent" in flag for flag in flags)).all()
    ott = frame[frame["type"] == "OTT"]
    assert ott["platforms"].map(lambda platforms: platforms == ["Unverified"]).all()
    assert apply_filters(frame, {"platforms": ["Android"]}).empty
    assert len(apply_filters(frame, {"platforms": ["Unverified"]})) == len(ott)
    assert any("1.5×IQR upper fence" in flag for flags in frame["data_quality_flags"] for flag in flags)
    for metadata in frame["estimation_metadata"]:
        for details in metadata.values():
            assert details["status"] in {"Known", "Estimated"}
            assert details["method"]
            assert details["confidence"] in {"High", "Medium", "Low"}

    scenario = {
        "media_types": ["Video"],
        "languages": ["Hindi", "English"],
        "geography": ["Top 8 metros"],
        "genders": ["Female"],
        "ages": ["25–34"],
        "premium_video": True,
        "floor_cpm_range": (int(frame.floor_cpm_inr.min()), 249),
    }
    results = apply_filters(frame, scenario)
    assert not results.empty, "Company scenario should return relevant properties"
    assert len(results) == 19, "Company scenario result set changed from the audited fixture"
    assert results["premium_video_eligible"].all()
    assert results["floor_cpm_inr"].lt(250).all()
    assert results["estimated_filtered_reach"].gt(0).all()
    assert results["environment_facets"].map(lambda values: "OTT" in values or "CTV" in values).all()
    exported = pd.read_csv(io.StringIO(results.to_csv(index=False)))
    assert len(exported) == len(results), "Filtered CSV export should round-trip all matched properties"

    # Multiple values inside a filter use OR; independent fields use AND.
    language_or = apply_filters(frame, {"languages": ["Tamil", "Telugu"]})
    assert language_or["languages"].map(lambda values: bool({"Tamil", "Telugu"}.intersection(values))).all()
    ctv_video = apply_filters(frame, {"environments": ["CTV"], "media_types": ["Video"]})
    assert not ctv_video.empty
    assert ctv_video["environment_facets"].map(lambda values: "CTV" in values).all()
    assert ctv_video["media_types"].map(lambda values: "Video" in values).all()
    assert apply_filters(frame, {}).estimated_filtered_reach.gt(0).all(), "Live inventory should never have zero reach"

    filter_cases = [
        ("platforms", ["Unverified"]),
        ("media_types", ["Display"]),
        ("environments", ["App"]),
        ("categories", ["Education"]),
        ("geography", ["Tamil Nadu"]),
        ("affinities", ["Cricket fans"]),
        ("genders", ["Female"]),
        ("ages", ["25–34"]),
        ("incomes", ["Premium"]),
        ("floor_cpm_range", (int(frame.floor_cpm_inr.min()), 249)),
        ("premium_video", True),
    ]
    for key, value in filter_cases:
        assert not apply_filters(frame, {key: value}).empty, f"Filter returned no expected matches: {key}"

    print(f"PASS: source and cleaned rows preserved ({len(frame)})")
    print("PASS: distributions total 100%; estimate metadata complete; floor CPM does not exceed source CPM")
    print(f"PASS: company scenario returns {len(results)} properties with positive modeled reach")
    print(f"PASS: OR language matching returns {len(language_or)} properties; AND environment/media logic works")
    print("PASS: platform, category, geography, affinity, demographic, CPM, and premium-video filters return matches")
    print("PASS: metro reach equals source monthly users multiplied by the estimated metro share")
    print("PASS: differentiated gender/income priors are Estimated/Low, OTT device support stays Unverified, and geography flags are visible")


if __name__ == "__main__":
    main()
