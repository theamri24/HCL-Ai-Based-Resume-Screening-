"""
pages/1_Jobs.py
Jobs management page.
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import streamlit as st
import pandas as pd

from services.database import fetch_all, fetch_one, execute

if not st.session_state.get("logged_in"):
    st.warning("Please login first.")
    st.stop()

st.set_page_config(page_title="Jobs", layout="wide")

css_path = BASE_DIR / "assets" / "style.css"
if css_path.exists():
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.markdown(
    """
    <div class="page-heading">
        <div class="page-eyebrow">HIRING WORKSPACE</div>
        <h1>Roles</h1>
        <p>Keep role requirements clear and see where each applicant stands.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

tab1, tab2 = st.tabs(["Role portfolio", "Create a role"])

with tab1:
    try:
        jobs = fetch_all("""
            SELECT j.id, j.title, j.description, j.required_skills,
                   j.minimum_experience, j.created_at,
                   u.name AS created_by_name,
                   (SELECT COUNT(*) FROM resumes WHERE job_id = j.id) AS applicant_count,
                   (SELECT AVG(resume_score) FROM predictions WHERE job_id = j.id) AS avg_score
            FROM jobs j
            LEFT JOIN users u ON u.id = j.created_by
            ORDER BY j.created_at DESC
        """)
    except Exception as e:
        st.error(f"Failed to load jobs: {e}")
        jobs = []

    if not jobs:
        st.markdown(
            '<div class="empty-state">No jobs yet.<br>'
            'Use "Create a role" to add your first job description.</div>',
            unsafe_allow_html=True,
        )
    else:
        total_applicants = sum(int(job["applicant_count"] or 0) for job in jobs)
        job_scores = [job["avg_score"] for job in jobs if job["avg_score"] is not None]
        average_fit = sum(job_scores) / len(job_scores) if job_scores else 0
        metric_cols = st.columns(3)
        metric_cols[0].metric("Roles in workspace", len(jobs))
        metric_cols[1].metric("Applicants", total_applicants)
        metric_cols[2].metric("Average fit score", f"{average_fit:.0f}/100" if job_scores else "—")

        jobs_df = pd.DataFrame([
            {
                "Role": job["title"],
                "Experience": f"{job['minimum_experience']}+ years",
                "Applicants": int(job["applicant_count"] or 0),
                "Average fit": round(job["avg_score"], 1) if job["avg_score"] is not None else None,
                "Required skills": job["required_skills"],
            }
            for job in jobs
        ])
        st.markdown('<div class="section-title">All roles</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-subtitle">Select a role below to review its requirements and applicants.</div>', unsafe_allow_html=True)
        st.dataframe(
            jobs_df,
            hide_index=True,
            width="stretch",
            column_config={
                "Role": st.column_config.TextColumn("Role", width="medium"),
                "Experience": st.column_config.TextColumn("Experience", width="small"),
                "Applicants": st.column_config.NumberColumn("Applicants", format="%d", width="small"),
                "Average fit": st.column_config.NumberColumn("Average fit", format="%.1f / 100", width="small"),
                "Required skills": st.column_config.TextColumn("Required skills", width="large"),
            },
        )

        role_labels = {
            f"{job['title']} · Role {job['id']}": job for job in jobs
        }
        selected_label = st.selectbox("Role details", list(role_labels))
        selected_job = role_labels[selected_label]
        with st.container(border=True):
            left, right = st.columns([3, 1])
            with left:
                st.markdown(f"### {selected_job['title']}")
                st.caption(
                    f"Role {selected_job['id']} · {selected_job['minimum_experience']}+ years · "
                    f"Posted by {selected_job['created_by_name'] or 'System'}"
                )
                st.markdown("**Required skills**")
                skills = [skill.strip() for skill in (selected_job["required_skills"] or "").split(",") if skill.strip()]
                st.markdown("  ".join(f"`{skill}`" for skill in skills) or "No skills specified.")
                with st.expander("Read full job description"):
                    st.write(selected_job["description"] or "No description provided.")
            with right:
                st.metric("Applicants", int(selected_job["applicant_count"] or 0))
                score = selected_job["avg_score"]
                st.metric("Average fit", f"{score:.1f}/100" if score is not None else "—")

with tab2:
    st.markdown(
        '<div class="section-title">Create a new role</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="section-subtitle">Add the core requirements candidates will be screened against.</div>',
        unsafe_allow_html=True,
    )

    with st.form("create_job_form", clear_on_submit=False):
        title = st.text_input("Job title", placeholder="Machine Learning Engineer")
        description = st.text_area(
            "Job description",
            placeholder="Describe role, responsibilities, expectations...",
            height=160,
        )
        required_skills = st.text_area(
            "Required skills (comma-separated)",
            placeholder="Python, Machine Learning, NLP, SQL, TensorFlow",
            height=80,
        )
        minimum_experience = st.number_input(
            "Minimum experience (years)",
            min_value=0, max_value=30, value=1, step=1,
        )

        submitted = st.form_submit_button("Create job", use_container_width=True)

    if submitted:
        errors = []
        if not title or not title.strip():
            errors.append("Job title is required.")
        if not description or not description.strip():
            errors.append("Job description is required.")
        if not required_skills or not required_skills.strip():
            errors.append("At least one required skill is needed.")

        if errors:
            for err in errors:
                st.error(err)
        else:
            try:
                skills_clean = ", ".join(
                    [s.strip() for s in required_skills.split(",") if s.strip()]
                )
                user_row = fetch_one(
                    "SELECT id FROM users WHERE email = :e",
                    {"e": st.session_state.user["email"]},
                )
                created_by = user_row["id"] if user_row else None

                execute(
                    """INSERT INTO jobs
                       (title, description, required_skills,
                        minimum_experience, created_by)
                       VALUES (:t, :d, :rs, :me, :cb)""",
                    {
                        "t": title.strip(),
                        "d": description.strip(),
                        "rs": skills_clean,
                        "me": int(minimum_experience),
                        "cb": created_by,
                    },
                )

                st.success(f"Job '{title}' created successfully.")
                st.info("Switch to 'All Jobs' tab to see it.")

            except Exception as e:
                st.error(f"Failed to create job: {e}")