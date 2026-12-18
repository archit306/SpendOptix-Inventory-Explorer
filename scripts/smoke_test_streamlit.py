"""Exercise the app's initial render and the company scenario with Streamlit AppTest."""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest


def _click(at: AppTest, label: str) -> AppTest:
    button = next(item for item in at.button if item.label == label)
    return button.click().run()


def _metric(at: AppTest, label: str) -> str:
    return next(item.value for item in at.metric if item.label == label or item.label.endswith(label))


def main() -> None:
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception, [error.message for error in app.exception]
    assert _metric(app, "Total properties") == "30"
    assert _metric(app, "Matching properties") == "30"
    assert any(item.label.endswith("Average source CPM") for item in app.metric)
    assert any(item.label.endswith("Estimated filtered reach") for item in app.metric)
    assert len(app.get("plotly_chart")) == 4
    assert {item.label for item in app.get("download_button")} == {
        "Export filtered inventory (CSV)", "Download cleaned dataset",
    }
    available_filters = {item.label for item in app.multiselect}
    assert {
        "Platform", "Media type", "Environment", "Geography", "Content category", "Language",
        "Audience affinity", "Gender", "Age", "Household income",
    }.issubset(available_filters)
    assert "Estimated floor CPM range (₹)" in {item.label for item in app.slider}
    assert "Premium video (heuristic)" in {item.label for item in app.checkbox}
    assert any(item.label.endswith("Source CPM") for item in app.metric)
    assert any(item.label.endswith("Estimated floor CPM") for item in app.metric)
    for label in ("Export filtered inventory (CSV)", "Download cleaned dataset"):
        download = next(item for item in app.get("download_button") if item.label == label)
        app = download.click().run()
        assert not app.exception, [error.message for error in app.exception]
        assert next(item.value for item in app.get("download_button") if item.label == label) is True
    table_values = app.dataframe[0].value
    numeric_columns = [
        column for column, dtype in table_values.dtypes.items()
        if pd.api.types.is_numeric_dtype(dtype)
    ]
    assert len(numeric_columns) >= 31, "CPM, reach, and audience shares should remain numeric for sorting"
    assert any("Source CPM" in column for column in numeric_columns)
    assert any("Female" in column for column in numeric_columns)
    assert any("Age" in column for column in numeric_columns)
    assert any("Income" in column for column in numeric_columns)

    app = _click(app, "Add current property")
    assert not app.exception, [error.message for error in app.exception]
    app.radio[0].set_value("Shortlist").run()
    assert not app.exception, [error.message for error in app.exception]
    assert app.selectbox, "Shortlist should expose a removable saved property"
    app = _click(app, "Remove from shortlist")
    assert not app.exception, [error.message for error in app.exception]

    app.radio[0].set_value("Budget tools").run()
    assert not app.exception, [error.message for error in app.exception]
    assert any(item.label == "Estimated impressions" for item in app.metric)
    app.radio[0].set_value("Inventory").run()

    platform_filter = next(item for item in app.multiselect if item.label == "Platform")
    app = platform_filter.set_value(["Unverified"]).run()
    assert not app.exception, [error.message for error in app.exception]
    app = _click(app, "Apply filters")
    assert _metric(app, "Matching properties") == "10"
    app = _click(app, "Clear all")
    assert _metric(app, "Matching properties") == "30"

    app = _click(app, "Load company test scenario")
    assert not app.exception, [error.message for error in app.exception]
    assert _metric(app, "Matching properties") == "19"
    assert app.multiselect, "Filter controls should remain available after applying a scenario"

    app = _click(app, "Clear all")
    assert not app.exception, [error.message for error in app.exception]
    assert _metric(app, "Matching properties") == "30"
    print(f"PASS: Streamlit render, filter controls and Apply/Clear, both CSV downloads, {len(numeric_columns)} sortable numeric columns, detail view, shortlist, budget estimator, and company scenario")


if __name__ == "__main__":
    main()
