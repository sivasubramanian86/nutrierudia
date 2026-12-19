"""NutriErudia visual command center. All default data is synthetic and local."""

from __future__ import annotations

import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from app.ledger import ActionProposal, ConsentActionLedger


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.getenv("NUTRIERUDIA_DATA_DIR", str(ROOT / "data" / "generated")))
STATUS_FILE = ROOT / "deployment" / "lab_status.json"
GCP_PROJECT = os.getenv("NUTRIERUDIA_GCP_PROJECT")
GCP_TABLES = {
    "children": "nutrition_learning_raw.children",
    "growth_measurements": "nutrition_learning_raw.growth_measurements",
    "attendance": "nutrition_learning_raw.attendance",
}
sys.path.insert(0, str(ROOT / "data" / "generator"))
from generate_nutrition_learning import generate  # noqa: E402


LABS = [
    ("01", "Data science", "BQML", "sql/01_features.sql · sql/02_bqml_nutrition.sql", "template"),
    ("02", "Knowledge grounding", "Knowledge Catalog", "knowledge/glossary.json · knowledge/context_bundle/", "local_bundle"),
    ("03", "Federated lakehouse", "BigLake + Iceberg", "lakehouse/ · sql/04_lakehouse_views.sql", "template"),
    ("04", "Operational data", "AlloyDB", "app/ledger.py · alloydb/", "local_sqlite_demo"),
    ("05", "Agent application", "ADK + MCP", "app/agents/ · toolbox/tools.yaml", "local_adk_source"),
]


def read_lab_status() -> dict[str, object]:
    if not STATUS_FILE.exists():
        return {"environment": "local", "cloud_project": None, "labs": {}}
    status = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
    if GCP_PROJECT:
        status["environment"] = "cloud mode"
        status["cloud_project"] = GCP_PROJECT
    return status


@st.cache_data(show_spinner=False)
def load_table(name: str) -> pd.DataFrame:
    if GCP_PROJECT:
        from google.cloud import bigquery

        client = bigquery.Client(project=GCP_PROJECT)
        table = GCP_TABLES[name]
        return client.query(f"SELECT * FROM `{GCP_PROJECT}.{table}` LIMIT 100000").to_dataframe()
    return pd.read_csv(DATA_DIR / f"{name}.csv.gz")


def make_demo_data() -> None:
    with st.spinner("Generating synthetic demonstration records…"):
        generate(DATA_DIR, seed=1729, children=250, months=24)
    st.success("Synthetic cohort ready. No cloud resources used.")
    st.cache_data.clear()


@st.cache_resource
def local_ledger() -> ConsentActionLedger:
    path = ROOT / ".local" / "action_ledger.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)
    return ConsentActionLedger(path)


def consent_flag(value: object) -> bool:
    return value if isinstance(value, bool) else str(value).lower() == "true"


st.set_page_config(page_title="NutriErudia | Command Center", page_icon="🌱", layout="wide")
st.markdown(
    """
    <style>
    .stApp { background: linear-gradient(145deg, #f7faf7 0%, #f3f6fb 60%, #f7f3eb 100%); }
    .hero { padding: 1.6rem 1.8rem; border-radius: 22px; color: #f8faf7;
            background: linear-gradient(115deg, #173f35, #27736a 60%, #81a88a);
            margin-bottom: 1rem; }
    .hero h1 { font-size: 2.25rem; margin: 0; }
    .hero p { margin: .45rem 0 0; opacity: .9; }
    .lab-card { background: rgba(255,255,255,.88); border: 1px solid #dfe8e1;
                border-radius: 16px; padding: 1rem; min-height: 150px; }
    .lab-number { color: #4c7968; font-weight: 700; letter-spacing: .08em; }
    .muted { color: #53645b; font-size: .92rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

status = read_lab_status()
st.markdown(
    '<div class="hero"><h1>NutriErudia</h1><p>Nutrition that stays long enough to become learning.</p></div>',
    unsafe_allow_html=True,
)
st.caption("Synthetic research prototype · No real child records · Not a clinical or eligibility tool")

with st.sidebar:
    st.title("Control room")
    st.write(f"Environment: **{status.get('environment', 'local')}**")
    st.write(f"Cloud project: **{status.get('cloud_project') or 'Not connected'}**")
    if GCP_PROJECT:
        st.caption("Charts read synthetic rows from BigQuery using the active service identity.")
    else:
        st.button("Generate synthetic demo cohort", on_click=make_demo_data, use_container_width=True)
        st.caption("This creates local sample files only. It does not enable APIs or deploy services.")

overview, cohort, labs, governance, case_review = st.tabs(
    ["Overview", "Nutrition & learning", "Five lab map", "Consent & meaning", "Case review"]
)

with overview:
    st.subheader("One governed path from signal to human review")
    flow = st.columns(5)
    flow_steps = [
        ("01 · Explore", "BigQuery ML", "Forward-looking synthetic signals"),
        ("02 · Ground", "Knowledge Catalog", "Reviewed definitions and context"),
        ("03 · Federate", "Iceberg lakehouse", "Cross-engine data in place"),
        ("04 · Review", "AlloyDB", "Consent, approval, audit"),
        ("05 · Assist", "ADK + MCP", "Scoped agent tools"),
    ]
    for column, (step, title, detail) in zip(flow, flow_steps):
        with column:
            st.markdown(
                f'<div class="lab-card"><div class="lab-number">{step}</div>'
                f'<h4>{title}</h4><div class="muted">{detail}</div></div>',
                unsafe_allow_html=True,
            )

    st.divider()
    st.subheader("Implementation evidence")
    lab_status = status.get("labs", {})
    evidence = pd.DataFrame(
        [
            {"Lab": title, "Concept": concept, "Current state": lab_status.get(key, "not_started"), "Evidence": files}
            for _, title, concept, files, key in LABS
        ]
    )
    st.dataframe(evidence, hide_index=True, use_container_width=True)
    st.info("Status reflects this repository's explicit deployment manifest. 'Template' or 'local' is not a live cloud check.")

with cohort:
    st.subheader("Synthetic cohort explorer")
    children_path = DATA_DIR / "children.csv.gz"
    if not GCP_PROJECT and not children_path.exists():
        st.info("Generate the small synthetic cohort from the sidebar to explore the charts.")
    else:
        try:
            children = load_table("children")
            growth = load_table("growth_measurements")
            attendance = load_table("attendance")
        except Exception as error:
            st.error(f"Could not load the selected synthetic data source: {error}")
            st.stop()
        total = len(children)
        health = int(children["consent_health"].astype(bool).sum())
        education = int(children["consent_education"].astype(bool).sum())
        both = int((children["consent_health"].astype(bool) & children["consent_education"].astype(bool)).sum())
        first, second, third, fourth = st.columns(4)
        first.metric("Synthetic children", f"{total:,}")
        second.metric("Health scope", f"{health:,}", f"{health / total:.0%}")
        third.metric("Education scope", f"{education:,}", f"{education / total:.0%}")
        fourth.metric("Both scopes", f"{both:,}", f"{both / total:.0%}")

        left, right = st.columns(2)
        with left:
            st.markdown("#### Consent coverage")
            coverage = pd.DataFrame(
                {"Children": [health, education, both]},
                index=["Health", "Education", "Both scopes"],
            )
            st.bar_chart(coverage, color="#3c8069")
        with right:
            st.markdown("#### Growth signal trend")
            growth["measured_at"] = pd.to_datetime(growth["measured_at"])
            trend = growth.groupby("measured_at")[["height_for_age_z", "weight_for_age_z"]].mean()
            st.line_chart(trend, color=["#247b68", "#cb8c45"])

        st.markdown("#### Attendance context by district")
        attendance["present"] = attendance["present"].astype(str).str.lower().eq("true")
        district_attendance = attendance.merge(children[["child_id", "district"]], on="child_id")
        st.bar_chart(district_attendance.groupby("district")["present"].mean(), color="#5575a6")
        st.caption("Values describe generated records only. They do not estimate real prevalence or outcomes.")

with labs:
    st.subheader("Five lab concepts, one NutriErudia story")
    lab_status = status.get("labs", {})
    cards = st.columns(2)
    for index, (number, title, concept, files, key) in enumerate(LABS):
        with cards[index % 2]:
            current = lab_status.get(key, "not_started")
            st.markdown(
                f'<div class="lab-card"><div class="lab-number">LAB {number}</div>'
                f'<h3>{title}</h3><p>{concept}</p><div class="muted">Status: {current}</div>'
                f'<div class="muted">{files}</div></div>',
                unsafe_allow_html=True,
            )
            with st.expander(f"Evidence and next cloud step · Lab {number}"):
                st.write(files)
                st.write(
                    {
                        "01": "Load generated tables, run feature SQL, then execute and inspect the BQML holdout.",
                        "02": "Publish the reviewed glossary/context set and verify LookupContext or catalog MCP results.",
                        "03": "Create an Iceberg table and verify catalog federation from BigQuery and a second engine.",
                        "04": "Run AlloyDB FDW and transaction checks, then delete the cluster after evidence capture.",
                        "05": "Connect scoped MCP toolsets, run the app, and verify the human approval audit trail.",
                    }[number]
                )

with governance:
    st.subheader("Consent follows every child-level read")
    st.markdown(
        """
        <div class="lab-card">
        <b>Health scope</b> authorizes health signals only.<br>
        <b>Education scope</b> authorizes learning signals only.<br>
        <b>Cross-domain review</b> requires both scopes.<br>
        <b>Operational action</b> requires a named human approval and a final consent check.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("Semantic guardrails")
    st.markdown(
        "- Stunting, wasting, and underweight remain distinct terms.\n"
        "- Anaemia is not treated as iron deficiency.\n"
        "- Absence alone does not establish dropout.\n"
        "- Learning support signals are not diagnoses or eligibility decisions."
    )
    glossary = json.loads((ROOT / "knowledge" / "glossary.json").read_text(encoding="utf-8"))
    st.markdown("#### Grounded definitions")
    st.dataframe(
        pd.DataFrame(glossary["entries"])[["term", "definition", "owner", "constraints"]],
        hide_index=True,
        use_container_width=True,
    )
    st.caption("The consent ledger is a local SQLite demonstration. Cloud identity and live authorization are not connected yet.")

with case_review:
    st.subheader("Caseworker review · synthetic demonstration")
    if GCP_PROJECT:
        st.warning("Writes are disabled in cloud mode. The local SQLite ledger is not a live AlloyDB consent service.")
    elif not children_path.exists():
        st.info("Generate the local synthetic cohort first. No case record will be created from cloud data.")
    else:
        children = load_table("children")
        child_ids = children["child_id"].astype(str).tolist()
        selected_child = st.selectbox("Synthetic child", child_ids)
        child = children.loc[children["child_id"].astype(str) == selected_child].iloc[0]
        action_type = st.selectbox("Proposed action", ["health_referral", "education_referral", "scheme_review"])
        worker = st.text_input("Caseworker name", placeholder="Required for approval")
        scopes = {
            "health_referral": ("health",),
            "education_referral": ("education",),
            "scheme_review": ("health", "education"),
        }[action_type]
        consent = {scope: consent_flag(child[f"consent_{scope}"]) for scope in ("health", "education")}
        allowed = all(consent[scope] for scope in scopes)
        st.write(f"Health scope: **{'Granted' if consent['health'] else 'Absent'}** · Education scope: **{'Granted' if consent['education'] else 'Absent'}**")
        proposal = ActionProposal(
            child_id=selected_child,
            action_type=action_type,
            owner=worker.strip() or "Named caseworker required",
            due_date=(date.today() + timedelta(days=7)).isoformat(),
            expected_benefit="Request caseworker follow-up; no eligibility or service decision.",
            idempotency_key=f"dashboard-demo-{selected_child}-{action_type}",
        )
        st.code(f"Proposal digest: {proposal.proposal_hash[:16]}…\nRequired scopes: {', '.join(scopes)}")
        st.caption("Consent comes from synthetic fixture flags. The approval and audit remain in the local SQLite demo ledger.")
        if st.button("Approve and save synthetic action", disabled=not allowed or not worker.strip()):
            ledger = local_ledger()
            for scope, granted in consent.items():
                if granted:
                    ledger.grant_demo_consent(selected_child, scope)
            approval_id = ledger.approve_action(proposal, caseworker_id=worker)
            action_id = ledger.commit_approved_action(
                proposal, approval_id=approval_id, caseworker_id=worker
            )
            st.success(f"Synthetic action recorded: {action_id}")
        if children_path.exists():
            events = local_ledger().audit_events() if (ROOT / ".local" / "action_ledger.sqlite3").exists() else []
            if events:
                st.markdown("#### Local audit trail")
                st.dataframe(pd.DataFrame(events), hide_index=True, use_container_width=True)
