"""SpendOptix Inventory Explorer — Streamlit entry point."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
from pathlib import Path
import sys
import traceback
from typing import Any

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
if not DATA_DIR.exists():
    DATA_DIR = ROOT / "Data"  # Keep the original directory's casing on case-sensitive hosts.
SOURCE_PATH = DATA_DIR / "inventory.csv"
CLEANED_PATH = DATA_DIR / "cleaned_inventory.csv"

st.set_page_config(page_title="SpendOptix Inventory Explorer", page_icon="◈", layout="wide")

# TEMPORARY CLOUD DIAGNOSTIC: remove this block after confirming the Cloud runtime path.
st.subheader("TEMPORARY CLOUD DIAGNOSTIC")
st.write("sys.executable")
st.code(sys.executable, language="text")
st.write("sys.version")
st.code(sys.version, language="text")
st.write("sys.path")
st.code("\n".join(sys.path), language="text")

try:
    _plotly_spec = importlib.util.find_spec("plotly")
    st.write('importlib.util.find_spec("plotly")')
    st.code(repr(_plotly_spec), language="text")
except Exception as exc:
    st.error(f'find_spec("plotly") failed: {type(exc).__name__}: {exc!r}')
    st.code(traceback.format_exc(), language="text")

try:
    _plotly_distribution_version = importlib.metadata.version("plotly")
    st.write('importlib.metadata.version("plotly")')
    st.code(_plotly_distribution_version, language="text")
except Exception as exc:
    st.error(f'metadata.version("plotly") failed: {type(exc).__name__}: {exc!r}')
    st.code(traceback.format_exc(), language="text")

_PLOTLY_IMPORT_ERRORS: list[str] = []
try:
    import plotly as _plotly

    st.write(f"import plotly: OK ({getattr(_plotly, '__file__', 'no __file__')})")
except Exception as exc:
    _PLOTLY_IMPORT_ERRORS.append(f"import plotly: {type(exc).__name__}: {exc!r}")
    st.error(_PLOTLY_IMPORT_ERRORS[-1])
    st.code(traceback.format_exc(), language="text")

try:
    import plotly.express as _plotly_express

    st.write(f"import plotly.express: OK ({getattr(_plotly_express, '__file__', 'no __file__')})")
except Exception as exc:
    _PLOTLY_IMPORT_ERRORS.append(f"import plotly.express: {type(exc).__name__}: {exc!r}")
    st.error(_PLOTLY_IMPORT_ERRORS[-1])
    st.code(traceback.format_exc(), language="text")

if _PLOTLY_IMPORT_ERRORS:
    render_property_detail = None
else:
    from src.components import render_property_detail

from src.data_cleaning import clean_inventory
from src.estimation import AGE_BANDS, AFFINITIES, CONTENT_CATEGORIES, INCOME_BANDS, LANGUAGES
from src.filter_engine import apply_filters
from src.metrics import format_reach, summarize

st.markdown(
    """
    <style>
      :root {
        --so-navy: #111827;
        --so-navy-soft: #1E293B;
        --so-blue: #3B82F6;
        --so-bg: #F8FAFC;
        --so-card: #FFFFFF;
        --so-border: #E2E8F0;
        --so-text: #0F172A;
        --so-muted: #64748B;
        --so-success: #16A34A;
      }
      .stApp {background:var(--so-bg); color:var(--so-text);}
      [data-testid="stMain"] .block-container {
        max-width:1640px;
        padding:3.35rem clamp(1rem, 2.8vw, 2.75rem) 4rem !important;
        overflow:visible;
      }
      [data-testid="stMain"] h1 {
        color:var(--so-navy);
        font-size:clamp(2rem, 3vw, 2.75rem);
        font-weight:750;
        letter-spacing:-.04em;
        line-height:1.12;
        margin:.05rem 0 .55rem;
      }
      [data-testid="stMain"] h2, [data-testid="stMain"] h3 {color:var(--so-navy); letter-spacing:-.02em;}
      .page-header {margin:0 0 1.6rem; overflow:visible;}
      .page-header .eyebrow {
        display:flex;
        align-items:center;
        gap:.65rem;
        min-height:1.25rem;
        margin:0 0 .55rem;
        padding:.1rem 0;
        overflow:visible;
        color:var(--so-blue);
        font-size:.72rem;
        font-weight:750;
        letter-spacing:.14em;
        line-height:1.5;
        text-transform:uppercase;
      }
      .page-header .eyebrow:before {content:""; display:block; width:28px; height:2px; flex:0 0 28px; background:var(--so-blue); border-radius:2px;}
      .page-header h1 {margin:.05rem 0 .5rem;}
      .page-header p {margin:0; color:var(--so-muted); font-size:1rem; line-height:1.6;}

      [data-testid="stSidebar"] {background:var(--so-navy); border-right:1px solid var(--so-navy-soft);}
      [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {color:#F8FAFC !important;}
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
      [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
      [data-testid="stSidebar"] label {color:#CBD5E1 !important;}
      [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {font-size:.82rem; font-weight:650;}
      [data-testid="stSidebar"] hr {border-color:#334155; margin:1.1rem 0;}
      .brand-lockup {display:flex; align-items:center; gap:.75rem; padding:.55rem 0 1.1rem;}
      .brand-mark {display:grid; place-items:center; width:2.5rem; height:2.5rem; border-radius:.8rem; background:var(--so-blue); color:#fff; font-size:1.12rem; font-weight:800; box-shadow:0 8px 18px rgba(59,130,246,.24);}
      .brand-copy {display:flex; flex-direction:column; gap:.08rem;}
      .brand-copy strong {color:#F8FAFC; font-size:1.22rem; letter-spacing:-.03em;}
      .brand-copy span {color:#94A3B8; font-size:.65rem; font-weight:700; letter-spacing:.13em; text-transform:uppercase;}
      .filter-section-title {display:flex; align-items:center; gap:.55rem; margin:.25rem 0 .55rem; color:#94A3B8; font-size:.68rem; font-weight:750; letter-spacing:.14em; text-transform:uppercase;}
      .filter-section-title:after {content:""; height:1px; flex:1; background:#334155;}
      .sidebar-note {margin:.15rem 0 .65rem; padding:.65rem .75rem; border:1px solid #334155; border-radius:.7rem; background:#172235; color:#CBD5E1; font-size:.74rem; line-height:1.5;}
      .sidebar-note strong {display:block; margin-bottom:.15rem; color:#F8FAFC; font-size:.75rem;}
      [data-testid="stSidebar"] [data-testid="stRadio"] label {padding:.38rem .5rem; border-radius:.65rem; transition:background .15s ease;}
      [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#1E293B;}
      [data-testid="stSidebar"] [data-baseweb="select"] > div {min-height:2.55rem; border-color:#334155 !important; border-radius:.65rem; background:#1E293B !important;}
      [data-testid="stSidebar"] [data-baseweb="select"] * {color:#E2E8F0;}
      [data-testid="stSidebar"] input {accent-color:var(--so-blue);}
      [data-testid="stSidebar"] button[kind="secondary"] {min-height:2.55rem; border-color:#334155; border-radius:.7rem; background:#1E293B; color:#F8FAFC; font-weight:650;}
      [data-testid="stSidebar"] button[kind="secondary"]:hover {border-color:#60A5FA; color:#fff;}
      [data-testid="stSidebar"] button[kind="primary"], button[kind="primary"] {min-height:2.65rem; border:1px solid var(--so-blue); border-radius:.7rem; background:var(--so-blue); color:#fff; font-weight:700; box-shadow:0 5px 14px rgba(59,130,246,.16);}
      [data-testid="stSidebar"] button[kind="primary"]:hover, button[kind="primary"]:hover {border-color:#2563EB; background:#2563EB;}

      [data-testid="stMetric"] {
        min-height:7.25rem;
        padding:1.15rem 1.25rem;
        border:1px solid var(--so-border);
        border-top:3px solid var(--so-blue);
        border-radius:1rem;
        background:var(--so-card);
        color:var(--so-text);
        box-shadow:0 8px 22px rgba(15,23,42,.045);
      }
      [data-testid="stMetricLabel"] p {color:var(--so-muted); font-size:.82rem; font-weight:650;}
      [data-testid="stMetricValue"] {color:var(--so-navy); font-size:clamp(1.6rem, 2.3vw, 2.1rem); font-weight:750; letter-spacing:-.035em;}
      .reach-note {margin:.45rem 0 1rem; padding:.65rem .85rem; border:1px solid #DBEAFE; border-left:3px solid var(--so-blue); border-radius:.65rem; background:#EFF6FF; color:#475569; font-size:.8rem; line-height:1.5;}
      [data-testid="stDownloadButton"] button, [data-testid="stButton"] button {min-height:2.55rem; border-radius:.7rem; font-weight:650;}
      [data-testid="stDataFrame"] {overflow:hidden; border:1px solid var(--so-border); border-radius:.85rem; background:var(--so-card); box-shadow:0 5px 18px rgba(15,23,42,.035);}
      [data-testid="stVerticalBlockBorderWrapper"] {border-color:var(--so-border) !important; border-radius:1rem !important; background:var(--so-card); box-shadow:0 8px 24px rgba(15,23,42,.035);}
      .detail-badges {display:flex; flex-wrap:wrap; gap:.5rem; margin:.15rem 0 .85rem;}
      .detail-badge {display:inline-flex; align-items:center; gap:.35rem; padding:.32rem .6rem; border:1px solid var(--so-border); border-radius:999px; color:#475569; background:#F8FAFC; font-size:.72rem; font-weight:700;}
      .detail-badge-estimate {border-color:#BFDBFE; color:#1D4ED8; background:#EFF6FF;}
      .detail-badge-confidence {border-color:#BBF7D0; color:#166534; background:#F0FDF4;}
      .detail-section-label {margin:.35rem 0 .45rem; color:var(--so-muted); font-size:.68rem; font-weight:750; letter-spacing:.13em; text-transform:uppercase;}

      @media (max-width: 900px) {
        [data-testid="stMain"] .block-container {padding:2.4rem 1rem 2.5rem !important;}
        [data-testid="stHorizontalBlock"] {flex-wrap:wrap !important; gap:.75rem !important;}
        [data-testid="stHorizontalBlock"] > div {min-width:min(100%, 245px) !important; flex:1 1 245px !important;}
        [data-testid="stDataFrame"] {max-width:100%;}
      }
      @media (max-width: 560px) {
        [data-testid="stMain"] .block-container {padding:1.8rem .75rem 2rem !important;}
        [data-testid="stHorizontalBlock"] > div {min-width:100% !important; flex-basis:100% !important;}
        .page-header {margin-bottom:1.15rem;}
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Preparing the cleaned inventory…")
def load_inventory(path_string: str, source_string: str) -> pd.DataFrame:
    cleaned_path = Path(path_string)
    if not cleaned_path.exists():
        clean_inventory(source_string, cleaned_path)
    frame = pd.read_csv(cleaned_path, encoding="utf-8-sig")
    list_columns = [
        "platforms", "media_types", "content_categories", "languages", "geographies",
        "state_geographies", "environment_facets", "affinities", "data_quality_flags",
    ]
    dict_columns = [
        "language_distribution", "gender_distribution", "age_distribution",
        "income_distribution", "estimation_metadata",
    ]
    for column in list_columns + dict_columns:
        frame[column] = frame[column].apply(json.loads)
    frame["premium_video_eligible"] = frame["premium_video_eligible"].astype(str).str.lower().eq("true")
    for column in ("cpm_inr", "floor_cpm_inr", "metro_reach_pct"):
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    frame["monthly_users"] = pd.to_numeric(frame["monthly_users"], errors="raise").astype("int64")
    return frame


def _set_filter_defaults() -> None:
    for key in (
        "draft_platforms", "draft_media_types", "draft_environments", "draft_categories",
        "draft_languages", "draft_geography", "draft_affinities", "draft_genders",
        "draft_ages", "draft_incomes",
    ):
        st.session_state.setdefault(key, [])
    st.session_state.setdefault("draft_premium_video", False)
    st.session_state.setdefault("draft_floor_range", (0, 500))
    st.session_state.setdefault("applied_filters", {})
    st.session_state.setdefault("shortlist_ids", [])
    st.session_state.setdefault("selected_property_id", "")


def _filter_sidebar(frame: pd.DataFrame) -> tuple[dict[str, Any], bool]:
    _set_filter_defaults()
    st.sidebar.markdown(
        '<div class="brand-lockup"><span class="brand-mark">S</span><div class="brand-copy"><strong>SpendOptix</strong><span>Media intelligence</span></div></div>',
        unsafe_allow_html=True,
    )
    pages = ["Inventory", "Shortlist", "Budget tools", "Methodology"]
    navigation_labels = {
        "Inventory": "▦  Inventory",
        "Shortlist": "☆  Shortlist",
        "Budget tools": "◫  Budget tools",
        "Methodology": "ⓘ  Methodology",
    }
    page = st.sidebar.radio("Workspace", pages, format_func=lambda value: navigation_labels[value], label_visibility="collapsed")
    st.sidebar.divider()
    st.sidebar.subheader("Filters")
    st.sidebar.markdown('<div class="filter-section-title">Inventory</div>', unsafe_allow_html=True)

    names = {
        "draft_platforms": ("Platform", ["Android", "iOS", "Web", "CTV/Smart TV", "Unverified"]),
        "draft_media_types": ("Media type", ["Display", "Video"]),
        "draft_environments": ("Environment", ["App", "OTT", "CTV", "Web/mWeb"]),
        "draft_geography": ("Geography", ["National", "Top 8 metros", "Andhra Pradesh", "Telangana", "Tamil Nadu", "Kerala", "Karnataka", "Uttar Pradesh", "Madhya Pradesh", "Delhi"]),
        "draft_categories": ("Content category", CONTENT_CATEGORIES),
        "draft_languages": ("Language", LANGUAGES),
    }
    floor_min = int(frame.floor_cpm_inr.min())
    floor_max = int(frame.floor_cpm_inr.max())
    current_range = st.session_state["draft_floor_range"]
    if current_range == (0, 500):
        st.session_state["draft_floor_range"] = (floor_min, floor_max)

    load_scenario = st.sidebar.button("Load company test scenario", width="stretch")
    if load_scenario:
        st.session_state["draft_platforms"] = []
        st.session_state["draft_media_types"] = ["Video"]
        st.session_state["draft_environments"] = []
        st.session_state["draft_categories"] = []
        st.session_state["draft_languages"] = ["Hindi", "English"]
        st.session_state["draft_geography"] = ["Top 8 metros"]
        st.session_state["draft_affinities"] = []
        st.session_state["draft_genders"] = ["Female"]
        st.session_state["draft_ages"] = ["25–34"]
        st.session_state["draft_incomes"] = []
        st.session_state["draft_premium_video"] = True
        min_floor = int(frame.floor_cpm_inr.min())
        max_floor = min(249, int(frame.floor_cpm_inr.max()))
        st.session_state["draft_floor_range"] = (min_floor, max_floor)

    clear_clicked = st.sidebar.button("Clear all", width="stretch")
    if clear_clicked:
        for key in (
            "draft_platforms", "draft_media_types", "draft_environments", "draft_categories",
            "draft_languages", "draft_geography", "draft_affinities", "draft_genders",
            "draft_ages", "draft_incomes",
        ):
            st.session_state[key] = []
        st.session_state["draft_floor_range"] = (int(frame.floor_cpm_inr.min()), int(frame.floor_cpm_inr.max()))
        st.session_state["draft_premium_video"] = False
        st.session_state["applied_filters"] = {}

    for key, (label, options) in names.items():
        st.sidebar.multiselect(label, options, key=key)
    st.sidebar.markdown(
        '<div class="sidebar-note"><strong>Platform availability</strong>OTT device support is unverified; the source does not identify Android, iOS, or Smart TV coverage.</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown('<div class="filter-section-title">Pricing and format</div>', unsafe_allow_html=True)
    st.sidebar.slider("Estimated floor CPM range (₹)", floor_min, floor_max, key="draft_floor_range", step=1)
    st.sidebar.caption("The company scenario uses estimated floor CPM below ₹250. Source CPM remains a separate reference value.")
    st.sidebar.checkbox("Premium video (heuristic)", key="draft_premium_video")

    st.sidebar.markdown('<div class="filter-section-title">Audience</div>', unsafe_allow_html=True)
    st.sidebar.multiselect("Audience affinity", AFFINITIES, key="draft_affinities")
    st.sidebar.multiselect("Gender", ["Male", "Female", "Unknown"], key="draft_genders")
    st.sidebar.multiselect("Age", AGE_BANDS, key="draft_ages")
    income_labels = {
        "Premium": "Premium · ₹1,00,000+",
        "Upper-Middle": "Upper-Middle · ₹60,000–99,999",
        "Middle": "Middle · ₹30,000–59,999",
        "Lower-Middle": "Lower-Middle · ₹15,000–29,999",
        "Value": "Value · under ₹15,000",
    }
    st.sidebar.multiselect("Household income", INCOME_BANDS, key="draft_incomes", format_func=lambda value: income_labels[value])
    apply_clicked = st.sidebar.button("Apply filters", type="primary", width="stretch")
    if apply_clicked or load_scenario:
        st.session_state["applied_filters"] = {
            "platforms": st.session_state["draft_platforms"],
            "media_types": st.session_state["draft_media_types"],
            "environments": st.session_state["draft_environments"],
            "categories": st.session_state["draft_categories"],
            "languages": st.session_state["draft_languages"],
            "geography": st.session_state["draft_geography"],
            "affinities": st.session_state["draft_affinities"],
            "genders": st.session_state["draft_genders"],
            "ages": st.session_state["draft_ages"],
            "incomes": st.session_state["draft_incomes"],
            "premium_video": st.session_state["draft_premium_video"],
            "floor_cpm_range": st.session_state["draft_floor_range"],
        }
    return page, bool(clear_clicked)


def _table_view(filtered: pd.DataFrame) -> pd.DataFrame:
    view = pd.DataFrame({
        "Property ID": filtered["property_id"],
        "Property name": filtered["property_name"],
        "Environment": filtered["environment_facets"].apply(lambda x: ", ".join(x)),
        "Platform": filtered["platforms"].apply(lambda x: ", ".join(x)),
        "Media type": filtered["media_types"].apply(lambda x: ", ".join(x)),
        "Content category": filtered["content_categories"].apply(lambda x: ", ".join(x)),
        "Languages": filtered["languages"].apply(lambda x: ", ".join(x)),
        "Source CPM (₹)": filtered["cpm_inr"],
        "Estimated floor CPM (₹)": filtered["floor_cpm_inr"],
        "Monthly users": filtered["monthly_users"],
        "Metro reach (%)": filtered["metro_reach_pct"],
        "Top 8 metro users": filtered["metro_reach_users"],
        "Estimated filtered reach": filtered["estimated_filtered_reach"],
        "Confidence": ["Low (estimates)" for _ in range(len(filtered))],
        "Review flags": filtered["data_quality_flags"].apply(len),
        "Male (%)": filtered["gender_distribution"].apply(lambda d: d.get("Male", 0)),
        "Female (%)": filtered["gender_distribution"].apply(lambda d: d.get("Female", 0)),
        "Unknown gender (%)": filtered["gender_distribution"].apply(lambda d: d.get("Unknown", 0)),
    })
    for band in AGE_BANDS:
        view[f"Age {band} (%)"] = filtered["age_distribution"].apply(lambda d: d.get(band, 0))
    for band in INCOME_BANDS:
        view[f"Income {band} (%)"] = filtered["income_distribution"].apply(lambda d: d.get(band, 0))
    for language in LANGUAGES:
        view[f"Language {language} (%)"] = filtered["language_distribution"].apply(lambda d: d.get(language, 0))
    return view


def _inventory_page(frame: pd.DataFrame, filtered: pd.DataFrame, filters: dict[str, Any]) -> None:
    st.markdown(
        '<header class="page-header"><div class="eyebrow">India · digital advertising inventory</div><h1>Inventory Explorer</h1><p>Compare source-provided inventory with clearly labeled planning estimates.</p></header>',
        unsafe_allow_html=True,
    )
    metrics = summarize(filtered, len(frame))
    cols = st.columns(4)
    cols[0].metric("▦ Total properties", f"{metrics['total_properties']:,}", help="Number of inventory records in the source sample.")
    cols[1].metric("✓ Matching properties", f"{metrics['matching_properties']:,}", help="Properties that match the applied filters.")
    cols[2].metric("₹ Average source CPM", f"₹{metrics['average_cpm']:,.0f}" if metrics["matching_properties"] else "—", help="Average of source-provided CPM for matching properties.")
    cols[3].metric("◎ Estimated filtered reach", format_reach(metrics["estimated_filtered_reach"]), help="Modeled property-level reach summed across matching inventory.")
    st.markdown('<div class="reach-note">Estimated reach is summed across properties and is not deduplicated across brands or inventory environments.</div>', unsafe_allow_html=True)

    c1, c2 = st.columns([1, 1])
    with c1:
        st.download_button(
            "Export filtered inventory (CSV)",
            data=filtered.to_csv(index=False).encode("utf-8-sig"),
            file_name="spendoptix_filtered_inventory.csv",
            mime="text/csv",
            disabled=filtered.empty,
        )
    with c2:
        st.download_button(
            "Download cleaned dataset",
            data=CLEANED_PATH.read_bytes(),
            file_name="cleaned_inventory.csv",
            mime="text/csv",
        )

    st.subheader("Inventory")
    if filtered.empty:
        st.info("No properties match these filters. Try broadening one or more selections, then choose Apply filters.")
        return
    st.caption("Source CPM is copied from the CSV; estimated floor CPM is a planning heuristic. Sort numeric columns by their headers, or select a row to open its detail view.")
    table = _table_view(filtered)
    try:
        event = st.dataframe(
            table, width="stretch", hide_index=True, height=470,
            on_select="rerun", selection_mode="single-row",
            column_config={
                "Property ID": None,
                "Property name": st.column_config.TextColumn(width="medium", help="Select a row to view the full property profile."),
                "Environment": st.column_config.TextColumn(width="small"),
                "Platform": st.column_config.TextColumn(width="small"),
                "Media type": st.column_config.TextColumn(width="small"),
                "Content category": st.column_config.TextColumn(width="medium"),
                "Languages": st.column_config.TextColumn(width="medium", help="Full language assignment is shown in the property detail view."),
                "Monthly users": st.column_config.NumberColumn(format="%d"),
                "Top 8 metro users": st.column_config.NumberColumn(format="%d"),
                "Estimated filtered reach": st.column_config.NumberColumn(format="%d"),
                "Source CPM (₹)": st.column_config.NumberColumn(format="₹%.0f", width="small"),
                "Estimated floor CPM (₹)": st.column_config.NumberColumn(format="₹%.0f", width="small"),
                "Metro reach (%)": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )
        selected_rows = event.selection.rows
        if selected_rows:
            st.session_state["selected_property_id"] = str(filtered.iloc[selected_rows[0]]["property_id"])
    except (TypeError, AttributeError):
        st.dataframe(table, width="stretch", hide_index=True, height=470)

    property_ids = filtered["property_id"].tolist()
    selected_id = st.session_state.get("selected_property_id", "")
    if selected_id not in property_ids:
        selected_id = property_ids[0]
    index = property_ids.index(selected_id)
    record = filtered.iloc[index].to_dict()
    st.divider()
    with st.container(border=True):
        render_property_detail(record, filters)

    st.divider()
    st.subheader("Shortlist")
    shortlisted = set(st.session_state.get("shortlist_ids", []))
    selected_label = f"{record['property_name']} · {record['environment']}"
    a, b = st.columns([1, 4])
    if record["property_id"] not in shortlisted:
        if a.button("Add current property", key="add_shortlist"):
            st.session_state["shortlist_ids"] = list(shortlisted | {record["property_id"]})
            st.rerun()
    else:
        if a.button("Remove current property", key="remove_shortlist"):
            st.session_state["shortlist_ids"] = [x for x in shortlisted if x != record["property_id"]]
            st.rerun()
    b.caption(f"Selected property: {selected_label}")


def _shortlist_page(frame: pd.DataFrame) -> None:
    st.title("Shortlist")
    ids = st.session_state.get("shortlist_ids", [])
    saved = frame[frame.property_id.isin(ids)]
    if saved.empty:
        st.info("Your shortlist is empty. Select a property in Inventory and add it to your shortlist.")
        return
    st.dataframe(_table_view(saved.assign(estimated_filtered_reach=saved.monthly_users)), width="stretch", hide_index=True)
    labels = {f"{row.property_name} · {row.environment}": row.property_id for row in saved.itertuples()}
    chosen = st.selectbox("Remove a property", list(labels))
    if st.button("Remove from shortlist"):
        st.session_state["shortlist_ids"] = [x for x in ids if x != labels[chosen]]
        st.rerun()


def _budget_page(filtered: pd.DataFrame) -> None:
    st.title("Budget tools")
    st.caption("Planning estimates use source CPM. Delivery and reach are not guaranteed.")
    if filtered.empty:
        st.info("Apply filters that return inventory to use the estimator.")
        return
    cpm_values = filtered.cpm_inr.tolist()
    labels = [f"{row.property_name} · {row.environment} (source CPM ₹{row.cpm_inr:g})" for row in filtered.itertuples()]
    selected = st.selectbox("Source CPM for planning", labels)
    cpm = float(cpm_values[labels.index(selected)])
    left, right = st.columns(2)
    with left:
        budget = st.number_input("Budget (₹)", min_value=0, value=100000, step=10000)
        impressions = budget / cpm * 1000 if cpm else 0
        st.metric("Estimated impressions", f"{impressions:,.0f}")
    with right:
        frequency = st.number_input("Assumed average frequency", min_value=1.0, value=3.0, step=0.5)
        reach = impressions / frequency if frequency else 0
        st.metric("Estimated reach at this frequency", f"{reach:,.0f}")
    st.caption(f"Formula uses the selected source CPM: budget ÷ CPM × 1,000. Reach estimate = impressions ÷ assumed frequency ({frequency:g}).")
    st.caption("This estimate does not deduplicate people across properties or apply delivery guarantees.")


def _methodology_page(frame: pd.DataFrame) -> None:
    st.title("Methodology and assumptions")
    st.markdown(
        """
        **Source data.** `Data/inventory.csv` is a project copy of the supplied sample. The original file `Data/SpendOptix inventory sample.csv` is preserved. CPM and monthly users are copied as source-provided values, not independently verified. The dataset does not define the user metric or provide measurement dates.

        **Estimated fields.** Platform availability, media type, environment facets, categories, languages, geography tags, floor CPM, metro reach, demographics, and affinities are derived without external research. These are Low-confidence estimates, not observed platform facts. Per-field method, status, and confidence are available in each property's detail view and the cleaned CSV.

        **OTT platform availability.** The source only labels OTT inventory. It does not identify Android, iOS, or Smart TV delivery for an individual property, so OTT rows are marked **Unverified** for platform. CTV and Web environment labels are mapped to their corresponding device classes as estimates, with per-property availability still unverified.

        **Geography and country coverage.** The source has no country or state field. The National tag is an assignment-context assumption, not evidence of India-only availability. Each row therefore carries a country-coverage review flag; non-Indian inventory cannot be reliably identified from the supplied columns.

        **Premium video and CPM.** In this prototype, “premium video” means Video inventory in an OTT or CTV/Smart TV environment. It does not mean a paid subscription tier, verified publisher quality, or audited brand safety. Source CPM is copied from the CSV. Estimated floor CPM is a separate synthetic planning heuristic. The company scenario filters on estimated floor CPM below ₹250; it does not filter source CPM.

        **Reach.** Eligible reach = supplied monthly users × selected geography share × selected gender share × selected age share × selected income share × selected language share. Shares are multiplied as if dimensions were independent. OR selections within one dimension are added and capped at 100%; different dimensions combine with AND through multiplication. Affinities qualify inventory but do not reduce reach because affinity-level audience percentages are absent. Results sum property-level reach and are not deduplicated across properties or environments.

        **Floor CPM.** A prototype price floor is calculated as 78% of source CPM for OTT, 80% for CTV, and 82% for Web/mWeb, rounded down to the nearest ₹5 and capped at source CPM. It is an illustrative planning value, not a seller quote.

        **Heuristic audience priors.** Gender and income priors vary by inferred content archetype (Sports, Family/Education, Finance, News, Regional, Entertainment, or General) and source environment (OTT, CTV, Web). Their exact base shares and environment adjustments are listed in README.md and each property's estimation method. Age uses category priors. Language shares use property-name cues or a 55% Hindi / 45% English fallback. Metro share uses 38% OTT / 42% CTV / 46% Web, reduced to 32% where regional name cues are present. Every demographic value is synthetic, marked Estimated with Low confidence, and is not platform analytics. No external source is claimed.

        **Duplicate handling.** Same-brand OTT and CTV rows, including JioHotstar and ZEE5, remain separate inventory records. The JioTV+ capitalization variant is normalized to a canonical brand for comparison, while its environment rows remain separate.

        **Data-quality flags.** Monthly-user values above the sample 1.5×IQR upper fence are flagged for review; CPM above ₹250 is flagged as a scenario-specific review point, not a statistical outlier. Multi-language OTT assignments and repeated canonical brands across environments are also flagged. Rows are preserved instead of silently removed or combined.

        **Known limitations.** The supplied file has no verified audience, platform availability, language, geography, demographic, pricing-floor, or content metadata. As a result, estimated audience results should not be used as a media plan or quote without replacement by validated data.
        """
    )
    st.subheader("Data quality snapshot")
    st.write(f"{len(frame)} input records · {frame.environment.nunique()} environments · no blank required fields in the audited source.")
    st.write("CPM values span ₹70–₹330. Monthly users span 50,000–350,000,000. CPM IQR screening found no formal outliers; values above ₹250 are flagged for review. Monthly-user IQR flags are shown per property.")
    st.subheader("AI-assisted development")
    st.write("AI assistance was used to structure the application, implement transparent prototype rules, and draft project documentation. No external research or fabricated sources were used.")


def main() -> None:
    if _PLOTLY_IMPORT_ERRORS:
        st.error("Plotly import checks failed. The app stopped after displaying the diagnostic details above.")
        st.stop()
    try:
        frame = load_inventory(str(CLEANED_PATH), str(SOURCE_PATH))
    except Exception as exc:  # Surface a helpful startup message rather than a cryptic traceback.
        st.error(f"Could not prepare the inventory: {exc}")
        st.stop()
    page, _ = _filter_sidebar(frame)
    filters = st.session_state.get("applied_filters", {})
    filtered = apply_filters(frame, filters)
    if page == "Inventory":
        _inventory_page(frame, filtered, filters)
    elif page == "Shortlist":
        _shortlist_page(frame)
    elif page == "Budget tools":
        _budget_page(filtered)
    else:
        _methodology_page(frame)


if __name__ == "__main__":
    main()
