"""Streamlit localhost demo for Cloud Infrastructure Auditor."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

DEMO_FILE = Path(__file__).resolve().parent.parent / "demo" / "sample_findings.json"
RISK_COLORS = {"low": "#22c55e", "medium": "#eab308", "high": "#ef4444"}


def load_payload(source: Path | None, uploaded_bytes: bytes | None) -> dict:
    if uploaded_bytes is not None:
        return json.loads(uploaded_bytes.decode("utf-8"))
    if source and source.exists():
        return json.loads(source.read_text(encoding="utf-8"))
    raise FileNotFoundError("No findings data available.")


def findings_dataframe(findings: list[dict]) -> list[dict]:
    rows = []
    for item in findings:
        rows.append(
            {
                "Resource ID": item["resource_id"],
                "Type": item["resource_type"],
                "Region": item["region"],
                "Status": item["status"],
                "Monthly Savings ($)": item["estimated_monthly_savings"],
                "Risk": item.get("risk_level", "low"),
                "Cleanup": item.get("cleanup_action", ""),
            }
        )
    return rows


def apply_filters(findings: list[dict], resource_type: str, region: str, risk: str) -> list[dict]:
    filtered = findings
    if resource_type != "All":
        filtered = [item for item in filtered if item["resource_type"] == resource_type]
    if region != "All":
        filtered = [item for item in filtered if item["region"] == region]
    if risk != "All":
        filtered = [item for item in filtered if item.get("risk_level", "low") == risk]
    return filtered


def savings_by_key(findings: list[dict], key: str) -> dict[str, float]:
    totals: dict[str, float] = {}
    for item in findings:
        label = item[key]
        totals[label] = totals.get(label, 0.0) + float(item["estimated_monthly_savings"])
    return dict(sorted(totals.items(), key=lambda pair: pair[1], reverse=True))


def main() -> None:
    st.set_page_config(
        page_title="Cloud Infra Auditor Demo",
        page_icon="☁️",
        layout="wide",
    )

    st.title("Cloud Infrastructure Auditor & Cost Optimizer")
    st.caption("Localhost demo — sample audit results for presentation")

    with st.sidebar:
        st.header("Data source")
        mode = st.radio("Choose data", ["Demo sample data", "Upload JSON export"])
        uploaded = None
        if mode == "Upload JSON export":
            uploaded = st.file_uploader("Findings JSON file", type=["json"])
        st.divider()
        st.markdown(
            """
**About this demo**
- Uses pre-built sample findings by default
- Upload a real `findings.json` from `cloud-auditor export`
- Read-only dashboard for demos and reviews
            """
        )

    try:
        payload = load_payload(
            DEMO_FILE if mode == "Demo sample data" else None,
            uploaded.getvalue() if uploaded is not None else None,
        )
    except FileNotFoundError:
        st.warning("Upload a findings JSON file to view results.")
        return
    except json.JSONDecodeError:
        st.error("Invalid JSON file.")
        return

    findings = payload.get("findings", [])
    metadata = payload.get("metadata", {})
    total_savings = payload.get(
        "total_estimated_monthly_savings",
        sum(item["estimated_monthly_savings"] for item in findings),
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Findings", len(findings))
    col2.metric("Est. monthly savings", f"${total_savings:,.2f}")
    col3.metric("Account / Project", metadata.get("account_id") or metadata.get("project_id", "—"))
    col4.metric("Regions scanned", len(metadata.get("regions", [])))

    if metadata.get("demo"):
        st.info("Showing **demo sample data**. No cloud credentials required.")

    st.subheader("Filters")
    f1, f2, f3 = st.columns(3)
    types = ["All"] + sorted({item["resource_type"] for item in findings})
    regions = ["All"] + sorted({item["region"] for item in findings})
    risks = ["All", "low", "medium", "high"]
    selected_type = f1.selectbox("Resource type", types)
    selected_region = f2.selectbox("Region", regions)
    selected_risk = f3.selectbox("Risk level", risks)

    filtered = apply_filters(findings, selected_type, selected_region, selected_risk)
    filtered_savings = sum(item["estimated_monthly_savings"] for item in filtered)

    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.markdown("**Savings by resource type**")
        st.bar_chart(savings_by_key(filtered, "resource_type"))
    with chart_right:
        st.markdown("**Savings by region**")
        st.bar_chart(savings_by_key(filtered, "region"))

    st.subheader(f"Findings ({len(filtered)}) — ${filtered_savings:,.2f}/mo")
    st.dataframe(findings_dataframe(filtered), use_container_width=True, hide_index=True)

    with st.expander("Raw JSON metadata"):
        st.json({"generated_at": payload.get("generated_at"), "metadata": metadata})


if __name__ == "__main__":
    main()
