"""Build the enriched output as a separate file; source data remains untouched."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .data_loader import load_source
from .estimation import enrich_record, serialize_record


def clean_inventory(source_path: str | Path, output_path: str | Path) -> pd.DataFrame:
    source = load_source(source_path)
    q1 = float(source["monthly_users"].quantile(0.25))
    q3 = float(source["monthly_users"].quantile(0.75))
    user_upper_fence = q3 + 1.5 * (q3 - q1)
    enriched_records = [enrich_record(row) for row in source.to_dict(orient="records")]
    brand_environments: dict[str, set[str]] = {}
    for record in enriched_records:
        brand_environments.setdefault(str(record["canonical_brand"]).casefold(), set()).add(str(record["type"]))

    for record in enriched_records:
        flags = ["Country coverage is absent from the source; India-wide coverage is an assignment-context estimate."]
        if float(record["monthly_users"]) > user_upper_fence:
            flags.append(
                f"Monthly users exceed the sample 1.5×IQR upper fence ({user_upper_fence:,.0f}); validate the source metric."
            )
        if float(record["cpm_inr"]) > 250:
            flags.append("CPM exceeds ₹250 review point used in the company scenario; no formal CPM IQR outlier was detected.")
        if len(record["languages"]) > 1 and record["type"] == "OTT":
            flags.append("Multi-language OTT classification is heuristic and should be verified.")
        environments = brand_environments[str(record["canonical_brand"]).casefold()]
        if len(environments) > 1:
            flags.append("Same canonical brand appears in multiple environments; rows are retained separately.")
        record["data_quality_flags"] = flags
        record["estimation_metadata"]["data_quality_flags"] = {
            "status": "Estimated",
            "method": "Deterministic audit rules: missing source geography, sample 1.5×IQR audience fence, scenario CPM review point, language heuristics, and canonical-brand environment overlap.",
            "confidence": "High",
        }

    enriched = [serialize_record(record) for record in enriched_records]
    result = pd.DataFrame(enriched)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(destination, index=False, encoding="utf-8-sig")
    return result


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    data_dir = project_root / "data"
    if not data_dir.exists():
        data_dir = project_root / "Data"
    clean_inventory(data_dir / "inventory.csv", data_dir / "cleaned_inventory.csv")
