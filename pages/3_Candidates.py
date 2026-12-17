"""
pages/3_Candidates.py
Candidate list with search, filter, sort.
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import streamlit as st
import pandas as pd

from services.database import fetch_all
from services.prediction_service import classify_recommendation, explain_recommendation

if not st.session_state.get("logged_in"):
    st.warning("Please login first.")
    st.stop()

st.set_page_config(page_title="Candidates", layout="wide")

css_path = BASE_DIR / "assets" / "style.css"
if css_path.exists():
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.markdown(
    """
    <div class="page-heading">
        <div class="page-eyebrow">APPLICANT PIPELINE</div>
        <h1>Candidates</h1>
        <p>Find a screening record, compare role fit, and review the evidence.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

try:
    rows = fetch_all("""
        SELECT
            p.id AS pred_id,
            c.id AS candidate_id,
            c.name, c.email, c.phone, c.education, c.experience,
            j.title AS job_title,
            r.original_filename, r.extracted_text,
            p.resume_score, p.skill_match_percentage, p.similarity_score,
            p.matched_skills, p.missing_skills, p.decision, p.created_at
        FROM predictions p
        JOIN candidates c ON c.id = p.candidate_id
        JOIN jobs j ON j.id = p.job_id
        JOIN resumes r ON r.id = p.resume_id
        ORDER BY p.created_at DESC
    """)
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

if not rows:
    st.markdown(
        '<div class="empty-state">No candidates yet.<br>'
        'Go to Upload Resume to add one.</div>',
        unsafe_allow_html=True,
    )
    st.stop()

df = pd.DataFrame(rows)
df["decision"] = df.apply(
    lambda row: classify_recommendation(
        float(row["resume_score"]), float(row["skill_match_percentage"] or 0)
    ),
    axis=1,
)
df["decision_reason"] = df.apply(
    lambda row: explain_recommendation(
        row["decision"],
        float(row["resume_score"]),
        float(row["skill_match_percentage"] or 0),
    ),
    axis=1,
)

st.markdown('<div class="section-title">Find a screening</div>', unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

with col1:
    search = st.text_input("Search candidates", placeholder="Name or email")
with col2:
    job_titles = ["All"] + sorted(df["job_title"].dropna().unique().tolist())
    job_filter = st.selectbox("Job", job_titles)
with col3:
    decision_filter = st.selectbox(
        "Pipeline status",
        ["All statuses", "Shortlisted", "Needs review", "Rejected"],
    )
with col4:
    sort_by = st.selectbox("Sort records",
                            ["Newest first", "Oldest first",
                             "Highest score", "Lowest score"])

score_min, score_max = st.slider("Score range", 0, 100, (0, 100), step=5)

filtered = df.copy()

if search.strip():
    s = search.strip().lower()
    filtered = filtered[
        filtered["name"].str.lower().str.contains(s, na=False)
        | filtered["email"].str.lower().str.contains(s, na=False)
    ]

if job_filter != "All":
    filtered = filtered[filtered["job_title"] == job_filter]

decision_value = {"All statuses": "All", "Needs review": "Review"}.get(
    decision_filter, decision_filter
)
if decision_value != "All":
    filtered = filtered[filtered["decision"] == decision_value]

filtered = filtered[
    (filtered["resume_score"] >= score_min)
    & (filtered["resume_score"] <= score_max)
]

if sort_by == "Newest first":
    filtered = filtered.sort_values("created_at", ascending=False)
elif sort_by == "Oldest first":
    filtered = filtered.sort_values("created_at", ascending=True)
elif sort_by == "Highest score":
    filtered = filtered.sort_values("resume_score", ascending=False)
elif sort_by == "Lowest score":
    filtered = filtered.sort_values("resume_score", ascending=True)

st.markdown(
    f'<div class="section-subtitle">Showing {len(filtered)} of {len(df)} screening records</div>',
    unsafe_allow_html=True,
)

if filtered.empty:
    st.markdown('<div class="empty-state">No candidates match filters.</div>',
                unsafe_allow_html=True)
    st.stop()

shortlisted_count = int((filtered["decision"] == "Shortlisted").sum())
review_count = int((filtered["decision"] == "Review").sum())
rejected_count = int((filtered["decision"] == "Rejected").sum())
average_score = float(filtered["resume_score"].mean()) if not filtered.empty else 0
metric_cols = st.columns(4)
metric_cols[0].metric("Shortlisted", shortlisted_count)
metric_cols[1].metric("Needs review", review_count)
metric_cols[2].metric("Rejected", rejected_count)
metric_cols[3].metric("Average fit score", f"{average_score:.0f}/100")

screenings = filtered[[
    "name", "job_title", "resume_score", "skill_match_percentage",
    "similarity_score", "decision", "decision_reason", "created_at",
]].rename(columns={
    "name": "Candidate",
    "job_title": "Applied role",
    "resume_score": "Fit score",
    "skill_match_percentage": "Skills match",
    "similarity_score": "Description match",
    "decision": "Pipeline status",
    "decision_reason": "Why this status",
    "created_at": "Screened",
})
st.dataframe(
    screenings,
    hide_index=True,
    width="stretch",
    column_config={
        "Fit score": st.column_config.ProgressColumn("Fit score", min_value=0, max_value=100, format="%.0f/100"),
        "Skills match": st.column_config.ProgressColumn("Skills match", min_value=0, max_value=100, format="%.0f%%"),
        "Description match": st.column_config.ProgressColumn("Description match", min_value=0, max_value=100, format="%.0f%%"),
        "Screened": st.column_config.DatetimeColumn("Screened", format="MMM D, YYYY"),
    },
)

profile_labels = {
    int(row["pred_id"]): f"{row['name']} · {row['job_title']} · {row['decision']}"
    for _, row in filtered.iterrows()
}
selected_id = st.selectbox(
    "Candidate application",
    list(profile_labels),
    format_func=profile_labels.get,
)
row = filtered[filtered["pred_id"] == selected_id].iloc[0]

if row["decision"] == "Shortlisted":
    st.success(f"Shortlisted for {row['job_title']}")
elif row["decision"] == "Rejected":
    st.error(f"Rejected for {row['job_title']}")
else:
    st.warning(f"Needs review for {row['job_title']}")
st.caption(f"Why: {row['decision_reason']}")

with st.container(border=True):
    profile_col, score_col = st.columns([3, 1])
    with profile_col:
        st.markdown(f"### {row['name']}")
        st.caption(f"{row['email']} · {row['phone'] or 'No phone provided'}")
        st.markdown(
            f"**Applied role:** {row['job_title']}  ·  **Education:** {row['education'] or 'Not provided'}  ·  **Experience:** {row['experience']:g} years"
        )
    with score_col:
        st.metric("Pipeline status", row["decision"])
        st.metric("Fit score", f"{row['resume_score']:.0f}/100")
        st.metric("Skills match", f"{row['skill_match_percentage']:.1f}%")

    skill_col, gap_col = st.columns(2)
    matched_skills = [skill.strip() for skill in (row["matched_skills"] or "").split(",") if skill.strip()]
    missing_skills = [skill.strip() for skill in (row["missing_skills"] or "").split(",") if skill.strip()]
    with skill_col:
        st.markdown("**Matched requirements**")
        st.markdown("  ".join(f"`{skill.title()}`" for skill in matched_skills) or "No matched skills recorded.")
    with gap_col:
        st.markdown("**Skills to verify**")
        st.markdown("  ".join(f"`{skill.title()}`" for skill in missing_skills) or "No skill gaps recorded.")

    with st.expander("Resume and screening details"):
        st.caption(f"File: {row['original_filename']} · Screened: {row['created_at']}")
        st.text_area(
            "Extracted resume text",
            value=row["extracted_text"] or "No text extracted.",
            height=220,
            key=f"resume_{row['pred_id']}",
        )

st.caption("Recommendations support recruiter review; they are not final hiring decisions.")