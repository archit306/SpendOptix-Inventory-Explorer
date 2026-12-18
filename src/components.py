"""Reusable Streamlit detail, chart, and methodology components."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from .filter_engine import explain_match, property_reach_share
from .metrics import format_reach


def _distribution_chart(title: str, distribution: dict[str, float], color: str = "#3B82F6") -> None:
    data = pd.DataFrame({"Segment": list(distribution), "Share (%)": list(distribution.values())})
    chart = px.bar(data, x="Segment", y="Share (%)", title=title, color_discrete_sequence=[color])
    chart.update_layout(
        template="plotly_white",
        height=300,
        margin=dict(l=10, r=12, t=52, b=8),
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        font=dict(family="Arial, sans-serif", color="#334155", size=12),
        title_font=dict(family="Arial, sans-serif", color="#0F172A", size=15),
        showlegend=False,
    )
    chart.update_xaxes(title=None, showgrid=False, tickfont=dict(color="#475569", size=11), automargin=True)
    chart.update_yaxes(title="Share (%)", range=[0, 100], gridcolor="#E2E8F0", zeroline=False, tickfont=dict(color="#64748B", size=10))
    chart.update_traces(hovertemplate="%{x}: %{y:.1f}%<extra></extra>", marker_line_width=0)
    st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})


def render_property_detail(record: dict[str, Any], filters: dict[str, Any]) -> None:
    st.subheader(str(record["property_name"]))
    st.caption(f"{', '.join(record['environment_facets'])} · {', '.join(record['platforms'])} · {', '.join(record['media_types'])}")
    st.markdown(
        '<div class="detail-badges"><span class="detail-badge">Source CPM and monthly users</span><span class="detail-badge detail-badge-estimate">Planning estimates</span><span class="detail-badge detail-badge-confidence">Low confidence</span></div>',
        unsafe_allow_html=True,
    )

    metric_cols = st.columns(5)
    metric_cols[0].metric("Source CPM", f"₹{record['cpm_inr']:,.0f}")
    metric_cols[1].metric("Estimated floor CPM", f"₹{record['floor_cpm_inr']:,.0f}")
    metric_cols[2].metric("Source monthly users", format_reach(record["monthly_users"]))
    targeted_reach = max(1, round(float(record["monthly_users"]) * property_reach_share(record, filters)))
    metric_cols[3].metric("Estimated Top 8 metro users", format_reach(record["metro_reach_users"]))
    metric_cols[4].metric("Estimated eligible reach", format_reach(targeted_reach))
    st.caption("Eligible reach is a modeled property-level estimate, not unique cross-property reach.")

    st.markdown('<div class="detail-section-label">Inventory profile</div>', unsafe_allow_html=True)
    st.write(
        f"Geography: {', '.join(record['geographies'])}  ·  Content: {', '.join(record['content_categories'])}  ·  "
        f"Languages: {', '.join(record['languages'])}  ·  Affinities: {', '.join(record['affinities']) or 'None inferred'}"
    )
    if record.get("data_quality_flags"):
        with st.expander(f"Data quality review ({len(record['data_quality_flags'])} flags)", expanded=False):
            for flag in record["data_quality_flags"]:
                st.write(f"• {flag}")
    if filters:
        with st.expander("Why this property appears", expanded=True):
            for reason in explain_match(record, filters):
                st.write(f"• {reason}")

    left, right = st.columns(2)
    with left:
        _distribution_chart("Gender distribution · estimate", record["gender_distribution"], "#3B82F6")
        _distribution_chart("Age distribution · estimate", record["age_distribution"], "#8B5CF6")
    with right:
        _distribution_chart("Household income · estimate", record["income_distribution"], "#14B8A6")
        _distribution_chart("Language distribution · estimate", record["language_distribution"], "#F59E0B")

    with st.expander("Field methods and confidence", expanded=False):
        metadata_rows = []
        for field, details in record["estimation_metadata"].items():
            metadata_rows.append({
                "Field": field.replace("_", " ").title(),
                "Status": details["status"],
                "Method": details["method"],
                "Confidence": details["confidence"],
            })
        metadata_rows.append({
            "Field": "Estimated eligible reach",
            "Status": "Estimated",
            "Method": "Source monthly users × selected geography, gender, age, income, and language shares. Dimensions are treated as independent; affinity has no reach multiplier.",
            "Confidence": "Low",
        })
        st.dataframe(pd.DataFrame(metadata_rows), hide_index=True, width="stretch")
