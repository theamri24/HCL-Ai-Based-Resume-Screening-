"""
pages/4_Analytics.py
Analytics dashboard.
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from services.database import fetch_all

if not st.session_state.get("logged_in"):
    st.warning("Please login first.")
    st.stop()

st.set_page_config(page_title="Analytics", layout="wide")

css_path = BASE_DIR / "assets" / "style.css"
if css_path.exists():
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.markdown(
    """
    <div class="page-heading">
        <div class="page-eyebrow">HIRING INSIGHTS</div>
        <h1>Analytics</h1>
        <p>Understand screening outcomes, role fit, and where applicants meet requirements.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

try:
    preds = fetch_all("""
        SELECT p.resume_score, p.skill_match_percentage, p.similarity_score,
               p.decision, p.created_at,
               c.name, c.experience, c.education,
               j.title AS job_title
        FROM predictions p
        JOIN candidates c ON c.id = p.candidate_id
        JOIN jobs j ON j.id = p.job_id
        ORDER BY p.created_at DESC
    """)
except Exception as e:
    st.error(f"Failed to fetch analytics: {e}")
    st.stop()

if not preds:
    st.markdown('<div class="empty-state">No predictions yet.</div>',
                unsafe_allow_html=True)
    st.stop()

df = pd.DataFrame(preds)

total = len(df)
shortlisted = len(df[df["decision"] == "Shortlisted"])
review = len(df[df["decision"] == "Review"])
rejected = len(df[df["decision"] == "Rejected"])
avg_score = df["resume_score"].mean()
avg_match = df["skill_match_percentage"].mean()
shortlist_rate = shortlisted / total * 100 if total else 0

st.markdown(
    f"""
    <div class="kpi-grid analytics-kpis">
        <div class="kpi-card accent-blue">
            <div class="kpi-label">Screenings</div>
            <div class="kpi-value">{total}</div>
            <div class="kpi-sub">Records in this workspace</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Average fit score</div>
            <div class="kpi-value">{avg_score:.0f}<span class="kpi-unit">/100</span></div>
            <div class="kpi-sub">Across all screening records</div>
        </div>
        <div class="kpi-card accent-green">
            <div class="kpi-label">Shortlist rate</div>
            <div class="kpi-value">{shortlist_rate:.0f}%</div>
            <div class="kpi-sub">{shortlisted} candidates recommended</div>
        </div>
        <div class="kpi-card accent-amber">
            <div class="kpi-label">Average skills match</div>
            <div class="kpi-value">{avg_match:.0f}%</div>
            <div class="kpi-sub">Required skills found in resumes</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="section-title">Screening outcomes</div>', unsafe_allow_html=True)
st.markdown('<div class="section-subtitle">A quick view of fit scores and the model recommendation mix.</div>', unsafe_allow_html=True)

chart_col, outcome_col = st.columns(2)
with chart_col:
    st.markdown("**Candidates by fit score**")
    ranges = [
        ("High fit · 75–100", 75, 101, "#16866c"),
        ("Moderate · 50–74", 50, 75, "#4e789f"),
        ("Developing · 25–49", 25, 50, "#d39a3c"),
        ("Low fit · 0–24", 0, 25, "#bd6660"),
    ]
    labels, counts, colors = [], [], []
    for label, lo, hi, color in ranges:
        count = len(df[(df["resume_score"] >= lo) & (df["resume_score"] < hi)])
        labels.append(label)
        counts.append(count)
        colors.append(color)

    fig = go.Figure()
    for label, count, color in zip(labels, counts, colors):
        fig.add_trace(go.Bar(
            y=[label], x=[count], orientation="h",
            marker=dict(color=color, line=dict(width=0)),
            text=f"  {count}", textposition="outside",
            textfont=dict(size=12, color="#334155", family="Inter"),
            width=0.58,
        ))
    max_count = max(counts) if counts else 1
    fig.update_layout(
        height=300,
        margin=dict(l=10, r=45, t=12, b=10),
        xaxis=dict(showgrid=True, gridcolor="#e9eeeb", zeroline=False,
                   showticklabels=False, range=[0, max_count * 1.35]),
        yaxis=dict(showgrid=False, zeroline=False,
                   tickfont=dict(size=11, color="#45534b", family="Inter")),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        showlegend=False, bargap=0.42,
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with outcome_col:
    st.markdown("**Recommendation mix**")
    fig = go.Figure(go.Pie(
        labels=["Shortlisted", "In review", "Not shortlisted"],
        values=[shortlisted, review, rejected],
        hole=0.66,
        sort=False,
        marker=dict(colors=["#16866c", "#d39a3c", "#bd6660"], line=dict(color="#ffffff", width=3)),
        textinfo="percent",
        textfont=dict(color="#ffffff", size=12),
        hovertemplate="%{label}: %{value} (%{percent})<extra></extra>",
    ))
    fig.update_layout(
        height=300,
        margin=dict(l=10, r=10, t=12, b=10),
        paper_bgcolor="#ffffff",
        showlegend=True,
        legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center", font=dict(size=10)),
        annotations=[dict(text=f"{total}<br><span style='font-size:10px'>screened</span>", x=0.5, y=0.5, showarrow=False, font=dict(size=18, color="#26372e"))],
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

# ----- Job-wise bars -----
st.markdown('<div class="section-title" style="margin-top:24px;">Role comparison</div>',
            unsafe_allow_html=True)
st.markdown('<div class="section-subtitle">Compare applicant volume and average fit score for each role.</div>', unsafe_allow_html=True)

job_stats = df.groupby("job_title").agg(
    candidates=("resume_score", "count"),
    avg_score=("resume_score", "mean"),
).reset_index()
job_stats["avg_score"] = job_stats["avg_score"].round(2)

col1, col2 = st.columns(2)

with col1:
    df_j = job_stats.sort_values("candidates", ascending=True)
    fig = go.Figure()
    for _, row in df_j.iterrows():
        fig.add_trace(go.Bar(
            y=[row["job_title"]], x=[row["candidates"]],
            orientation="h",
            marker=dict(color="#4e789f", line=dict(width=0)),
            text=f"  {int(row['candidates'])}",
            textposition="outside",
            textfont=dict(size=12, color="#0f172a", family="Inter"),
            width=0.55,
        ))
    mv = df_j["candidates"].max() if len(df_j) else 1
    fig.update_layout(
        height=max(220, len(df_j) * 50 + 80),
        margin=dict(l=10, r=50, t=10, b=10),
        xaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False,
                   showticklabels=False, range=[0, mv * 1.35]),
        yaxis=dict(showgrid=False, zeroline=False,
                   tickfont=dict(size=12, color="#334155", family="Inter"),
                   automargin=True),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        showlegend=False, bargap=0.4,
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with col2:
    df_j = job_stats.sort_values("avg_score", ascending=True)
    fig = go.Figure()
    for _, row in df_j.iterrows():
        fig.add_trace(go.Bar(
            y=[row["job_title"]], x=[row["avg_score"]],
            orientation="h",
            marker=dict(color="#16866c", line=dict(width=0)),
            text=f"  {row['avg_score']:.1f}",
            textposition="outside",
            textfont=dict(size=12, color="#0f172a", family="Inter"),
            width=0.55,
        ))
    mv = df_j["avg_score"].max() if len(df_j) else 1
    fig.update_layout(
        height=max(220, len(df_j) * 50 + 80),
        margin=dict(l=10, r=50, t=10, b=10),
        xaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False,
                   showticklabels=False, range=[0, mv * 1.35]),
        yaxis=dict(showgrid=False, zeroline=False,
                   tickfont=dict(size=12, color="#334155", family="Inter"),
                   automargin=True),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        showlegend=False, bargap=0.4,
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

# ----- Recent predictions table -----
st.markdown('<div class="section-title" style="margin-top:24px;">Recent screening records</div>',
            unsafe_allow_html=True)

recent = df.head(20)[
    ["name", "job_title", "experience", "resume_score",
     "skill_match_percentage", "similarity_score", "decision"]
].copy()
recent.columns = ["Candidate", "Role", "Experience (years)", "Fit score",
                  "Skills match", "Description match", "Recommendation"]
recent["Fit score"] = recent["Fit score"].round(1)
recent["Skills match"] = recent["Skills match"].round(1)
recent["Description match"] = recent["Description match"].round(1)

st.dataframe(recent, width="stretch", hide_index=True)

st.caption("Analytics are AI-assisted. Final hiring decisions should be human-reviewed.")