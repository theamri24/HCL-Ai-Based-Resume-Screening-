"""
app.py
Main application - Login + Dashboard
"""

import sys
import html
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

DEMO_USERNAME = "amritesh"
DEMO_EMAIL = "amritesh@resume.local"
DEMO_PASSWORD = "amritesh@24"
DEMO_USER_NAME = "Demo User"
DEMO_USER_EMAIL = "demo.user@hiresight.local"
DEMO_USER_PASSWORD = "User@12345"

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from passlib.hash import bcrypt

from services.database import fetch_one, fetch_all, execute

st.set_page_config(
    page_title="HireSight | Recruiter Workspace",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ------------------------------------------------------------
# Bootstrap model + seed data on first cloud run
# ------------------------------------------------------------
try:
    from services.bootstrap_model import ensure_model
    ensure_model()
except Exception:
    pass

try:
    from services.seed_data import seed
    seed()
except Exception:
    pass

# ------------------------------------------------------------
# Load custom CSS
# ------------------------------------------------------------
css_path = BASE_DIR / "assets" / "style.css"
if css_path.exists():
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ------------------------------------------------------------
# Session state
# ------------------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user = None
if "screen" not in st.session_state:
    st.session_state.screen = "home"
requested_screen = st.query_params.get("screen")
if requested_screen in {"home", "login"}:
    st.session_state.screen = requested_screen


# ------------------------------------------------------------
# Admin bootstrap
# ------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def ensure_admin_user():
    try:
        user = fetch_one(
            "SELECT id, password_hash FROM users WHERE email = :e",
            {"e": DEMO_EMAIL},
        )
        if user and user.get("password_hash"):
            return True

        legacy_user = fetch_one(
            "SELECT id FROM users WHERE email = :e",
            {"e": "admin@resume.com"},
        )
        new_hash = bcrypt.hash(DEMO_PASSWORD)
        if legacy_user:
            execute(
                """UPDATE users
                   SET name = :n, email = :e, password_hash = :p, role = :r
                   WHERE id = :id""",
                {"n": "Amritesh", "e": DEMO_EMAIL, "p": new_hash,
                 "r": "admin", "id": legacy_user["id"]},
            )
        else:
            execute(
                """INSERT INTO users (name, email, password_hash, role)
                   VALUES (:n, :e, :p, :r)""",
                {"n": "Amritesh", "e": DEMO_EMAIL,
                 "p": new_hash, "r": "admin"},
            )
        return True
    except Exception:
        return False


def do_login(identifier: str, password: str, required_role: str) -> bool:
    user = fetch_one(
        """SELECT id, name, email, password_hash, role
           FROM users
           WHERE (lower(email) = :identifier
                  OR (:identifier = :username AND lower(name) = :username))
             AND role = :role AND is_active = 1""",
        {
            "identifier": identifier.strip().lower(),
            "username": DEMO_USERNAME,
            "role": required_role,
        },
    )
    if not user:
        return False
    try:
        if bcrypt.verify(password, user["password_hash"]):
            st.session_state.logged_in = True
            st.session_state.user = {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"],
            }
            return True
    except Exception:
        return False
    return False


def create_user_account(name: str, email: str, password: str) -> bool:
    normalized_email = email.strip().lower()
    if fetch_one(
        "SELECT id FROM users WHERE lower(email) = :email",
        {"email": normalized_email},
    ):
        return False

    execute(
        """INSERT INTO users (name, email, password_hash, role)
           VALUES (:name, :email, :password_hash, 'user')""",
        {
            "name": name.strip(),
            "email": normalized_email,
            "password_hash": bcrypt.hash(password),
        },
    )
    return True


def render_public_navigation(is_login=False):
    nav_links = [
        ("How it works", "how-it-works"),
        ("ATS signals", "ats-check"),
        ("Human review", "human-review"),
        ("FAQs", "faq"),
    ]
    home_target = "/?screen=home#"
    links_html = "".join(
        f'<a href="{home_target + anchor if is_login else "#" + anchor}" target="_self">{label}</a>'
        for label, anchor in nav_links
    )
    if is_login:
        actions_html = '<a class="public-nav-secondary" href="/?screen=home" target="_self">Back home</a>'
    else:
        actions_html = (
            '<a class="public-nav-secondary" href="/?screen=login#login-form" target="_self">Sign in</a>'
            '<a class="public-nav-primary" href="/?screen=login#login-form" target="_self">Get started</a>'
        )

    st.html(
        f"""
        <nav class="site-navbar" aria-label="Main navigation">
            <a class="public-brand" href="/?screen=home" target="_self" aria-label="HireSight home">
                <span><b>HireSight</b><small>Hiring, with clarity</small></span>
            </a>
            <div class="public-nav-links">{links_html}</div>
            <div class="public-nav-actions">{actions_html}</div>
        </nav>
        """,
        width="stretch",
    )


def landing_page():
    st.markdown(
        "<style>section[data-testid='stSidebar'], header[data-testid='stHeader']{display:none!important}</style>",
        unsafe_allow_html=True,
    )
    render_public_navigation()
    st.html(
        """
        <main class="landing-shell">
            <section class="landing-hero" id="how-it-works">
                <div class="hero-copy">
                    <div class="landing-kicker"><span></span> SMARTER RESUME REVIEW</div>
                    <h1>Know what to look for.<br><em>Find who fits.</em></h1>
                    <p>Bring role requirements and candidate experience into one clear review. See relevant skills, readable fit signals, and the details your team needs to decide what happens next.</p>
                    <div class="hero-actions"><a href="?screen=login#login-form" target="_self">Open recruiter workspace</a><a href="#ats-check" target="_self">See how screening works</a></div>
                    <div class="hero-proof"><span>01&nbsp; Role criteria</span><i></i><span>02&nbsp; Candidate signals</span><i></i><span>03&nbsp; Human decision</span></div>
                </div>
                <div class="hero-art" aria-label="Illustration of a resume review workspace">
                    <div class="hero-orbit orbit-one"></div><div class="hero-orbit orbit-two"></div>
                    <div class="hero-resume-card">
                        <div class="hero-card-top"><span class="window-lines"></span><span class="avatar-dot">AC</span></div>
                        <div class="hero-resume-content"><div class="hero-person"><b>Andrea Clark</b><span>Product analyst</span></div><div class="hero-line wide"></div><div class="hero-label">PROFILE SUMMARY</div><div class="hero-line"></div><div class="hero-line"></div><div class="hero-label">RECENT EXPERIENCE</div><div class="hero-line wide"></div><div class="hero-line"></div><div class="hero-skills"><span>SQL</span><span>Research</span><span>Reporting</span></div></div>
                    </div>
                    <div class="hero-score-card"><span>ROLE ALIGNMENT</span><strong>82<small>/100</small></strong><i><u></u></i><b>Strong fit</b></div>
                    <div class="hero-status-card"><span>✓</span><div><b>Review ready</b><small>Key signals summarized</small></div></div>
                </div>
            </section>

            <section class="story-panel story-ats" id="ats-check">
                <div class="story-visual">
                    <div class="resume-window">
                        <div class="resume-topbar"><span class="window-lines"></span><span class="avatar-dot">AC</span></div>
                        <div class="resume-layout">
                            <aside class="resume-tools"><b>SCREENING</b><span>Overview</span><span class="tool-active">Skills match</span><span>Experience</span><span>Education</span></aside>
                            <article class="resume-paper">
                                <div class="resume-person"><div><strong>Andrea Clark</strong><small>Product analyst</small></div><span class="match-pill">GOOD MATCH</span></div>
                                <div class="resume-rule"></div>
                                <div class="resume-section-title">PROFILE SUMMARY</div>
                                <div class="resume-copy-lines"><i></i><i></i><i></i></div>
                                <div class="resume-section-title">EXPERIENCE</div>
                                <div class="resume-job"><b>Business analyst</b><small>Northstar Labs · 2021 — Present</small></div>
                                <div class="resume-copy-lines short"><i></i><i></i></div>
                                <div class="resume-section-title">MATCHED SKILLS</div>
                                <div class="resume-tags"><span>SQL</span><span>Research</span><span>Reporting</span></div>
                            </article>
                        </div>
                    </div>
                    <div class="ats-score-float"><span>EXAMPLE ROLE ALIGNMENT</span><strong>82<small>/100</small></strong><div><i></i></div><b>Strong fit</b></div>
                </div>
                <div class="story-copy">
                    <div class="story-index">01 / ATS READINESS</div>
                    <h2>See the fit, not just the file.</h2>
                    <p>Review role-related skills, experience, and keywords together. A clear summary helps recruiters understand where a candidate aligns before opening every document.</p>
                    <div class="story-note"><span>01</span> Skills and keywords, in context</div>
                    <div class="story-note"><span>02</span> A readable score with clear signals</div>
                </div>
            </section>

            <section class="story-panel story-score" id="human-review">
                <div class="story-visual score-visual">
                    <div class="score-topline"><span>EXAMPLE SCREENING SUMMARY</span><span class="score-date">ROLE FIT PREVIEW</span></div>
                    <div class="score-overview"><div><small>OVERALL FIT</small><strong>78<span>/100</span></strong><em>Good alignment</em></div><div class="score-donut"><div><b>78%</b><small>fit score</small></div></div></div>
                    <div class="signal-list">
                        <div><span>Required skills</span><b>8 / 10</b><i><u style="width:80%"></u></i></div>
                        <div><span>Relevant experience</span><b>4.5 yrs</b><i><u style="width:68%"></u></i></div>
                        <div><span>Role keywords</span><b>Strong</b><i><u style="width:74%"></u></i></div>
                    </div>
                    <div class="score-footer"><span class="score-check">✓</span><span>Review signals alongside the resume</span><b>View profile</b></div>
                </div>
                <div class="story-copy">
                    <div class="story-index">02 / HUMAN REVIEW</div>
                    <h2>Keep every decision explainable.</h2>
                    <p>Use consistent criteria to organize your review, while keeping hiring decisions with your team. Compare candidates and see which signals informed the recommendation.</p>
                    <div class="story-note"><span>03</span> Consistent criteria across applicants</div>
                    <div class="story-note"><span>04</span> Recruiter-led decisions, every time</div>
                </div>
            </section>

            <section class="checks-section" aria-labelledby="checks-title">
                <div class="section-heading"><div class="story-index">A CLEARER FIRST REVIEW</div><h2 id="checks-title">The details that help you decide.</h2><p>Bring the most useful parts of a resume into one review, without losing the human context.</p></div>
                <div class="checks-grid">
                    <article><span>01</span><h3>Role skills</h3><p>Compare the candidate's experience with the skills listed for the role.</p></article>
                    <article><span>02</span><h3>Relevant experience</h3><p>Understand years and experience signals alongside role requirements.</p></article>
                    <article><span>03</span><h3>Resume readability</h3><p>Extract PDF and DOCX content into a consistent, searchable review.</p></article>
                    <article><span>04</span><h3>Decision context</h3><p>Keep score, skill match, and recruiter judgment visible together.</p></article>
                </div>
            </section>

            <section class="start-panel" id="start-review">
                <div><div class="story-index">READY WHEN YOU ARE</div><h2>Make the next review a little clearer.</h2><p>Sign in to manage roles, screen resumes, and follow your candidate pipeline.</p></div>
                <a href="?screen=login#login-form" target="_self">Get started</a>
            </section>

            <section class="faq-section" id="faq">
                <div class="story-index">QUICK ANSWERS</div><h2>Questions, answered.</h2>
                <details><summary>What does the fit score represent?</summary><p>It summarizes role-related skills, experience, and resume signals. Use it as a guide for review, not as a hiring decision on its own.</p></details>
                <details><summary>Can I screen PDF and DOCX resumes?</summary><p>Yes. The recruiter workspace accepts PDF and DOCX files and extracts readable text for screening.</p></details>
                <details><summary>Who makes the final hiring decision?</summary><p>Your hiring team does. Screening results are decision support and should be reviewed alongside the original resume and interview evidence.</p></details>
            </section>
            <footer class="landing-footer"><span>HIRESIGHT</span><span>Built for thoughtful hiring.</span></footer>
        </main>
        """,
        width="stretch",
    )


def login_screen():
    st.markdown(
        "<style>section[data-testid='stSidebar'], header[data-testid='stHeader']{display:none!important}</style>",
        unsafe_allow_html=True,
    )
    render_public_navigation(is_login=True)
    form_col, detail_col = st.columns([1, 1], gap="large", vertical_alignment="center")
    with form_col:
        st.markdown(
            '<div id="login-form" class="login-title">Welcome to HireSight</div><div class="login-subtitle">Choose your workspace</div>',
            unsafe_allow_html=True,
        )
        admin_tab, user_tab = st.tabs(["Admin", "User"])

        with user_tab:
            user_mode = st.radio(
                "User access",
                ["Sign in", "Create account"],
                horizontal=True,
                label_visibility="collapsed",
                key="user_access_mode",
            )
            if user_mode == "Sign in":
                with st.form("user_login_form", clear_on_submit=False):
                    user_email = st.text_input("Email", placeholder="you@example.com")
                    user_password = st.text_input("Password", type="password")
                    user_submit = st.form_submit_button("Sign in", width="stretch")
                if user_submit:
                    if do_login(user_email, user_password, "user"):
                        st.query_params.clear()
                        st.rerun()
                    st.error("User account not found or password is incorrect.")
            else:
                with st.form("user_register_form", clear_on_submit=False):
                    new_name = st.text_input("Full name", placeholder="Your name")
                    new_email = st.text_input("Email", placeholder="you@example.com")
                    new_password = st.text_input("Create password", type="password")
                    confirm_password = st.text_input("Confirm password", type="password")
                    register_submit = st.form_submit_button(
                        "Create user account", width="stretch"
                    )
                if register_submit:
                    if not new_name.strip() or "@" not in new_email:
                        st.error("Enter your name and a valid email address.")
                    elif len(new_password) < 8:
                        st.error("Use a password with at least 8 characters.")
                    elif new_password != confirm_password:
                        st.error("The passwords do not match.")
                    elif not create_user_account(new_name, new_email, new_password):
                        st.error("An account with that email already exists.")
                    else:
                        do_login(new_email, new_password, "user")
                        st.query_params.clear()
                        st.rerun()

            st.markdown(
                f'<div class="login-hint demo-user-hint"><div class="login-hint-label">Demo user access</div><code>{DEMO_USER_EMAIL}</code><br><span>Password</span> <code>{DEMO_USER_PASSWORD}</code></div>',
                unsafe_allow_html=True,
            )

        with admin_tab:
            st.markdown(
                '<p class="login-role-note">Recruiter administration and candidate review</p>',
                unsafe_allow_html=True,
            )
            with st.form("admin_login_form", clear_on_submit=False):
                admin_identifier = st.text_input(
                    "Admin username or email", placeholder=DEMO_USERNAME
                )
                admin_password = st.text_input("Admin password", type="password")
                admin_submit = st.form_submit_button("Admin sign in", width="stretch")
                st.markdown(
                    f'<div class="login-footer-divider"></div><div class="login-hint"><div class="login-hint-label">Demo admin access</div><code>{DEMO_USERNAME}</code> &nbsp;/&nbsp; <code>{DEMO_PASSWORD}</code></div>',
                    unsafe_allow_html=True,
                )
            if admin_submit:
                if do_login(admin_identifier, admin_password, "admin"):
                    st.query_params.clear()
                    st.rerun()
                st.error("Admin account not found or password is incorrect.")
    with detail_col:
        st.html(
            """
            <section class="login-details">
                <div class="story-index">YOUR HIRING WORKSPACE</div>
                <h1>Everything in its right place.</h1>
                <p>Move from role setup to candidate review with one shared view of the pipeline.</p>
                <div class="login-detail-row"><span>01</span><div><b>Manage open roles</b><small>Keep job requirements and applicant counts together.</small></div></div>
                <div class="login-detail-row"><span>02</span><div><b>Review candidate fit</b><small>Compare scores, skills, and experience in context.</small></div></div>
                <div class="login-detail-row"><span>03</span><div><b>Track the pipeline</b><small>See decisions and screening activity as it changes.</small></div></div>
            </section>
            """,
            width="stretch",
        )


# ------------------------------------------------------------
# Charts
# ------------------------------------------------------------
def chart_decision_breakdown(shortlisted, review, rejected):
    total = shortlisted + review + rejected
    data = pd.DataFrame({
        "Decision": ["Shortlisted", "In Review", "Rejected"],
        "Count": [shortlisted, review, rejected],
        "Color": ["#15803d", "#b45309", "#b91c1c"],
    })

    fig = go.Figure()
    for _, row in data.iterrows():
        pct = (row["Count"] / total * 100) if total else 0
        fig.add_trace(go.Bar(
            y=[row["Decision"]],
            x=[row["Count"]],
            orientation="h",
            marker=dict(color=row["Color"], line=dict(width=0)),
            text=f"  {row['Count']}  ({pct:.0f}%)",
            textposition="outside",
            textfont=dict(size=13, color="#0f172a", family="Inter"),
            hovertemplate=(
                f"<b>{row['Decision']}</b><br>"
                f"Count: {row['Count']}<br>"
                f"Share: {pct:.1f}%<extra></extra>"
            ),
            width=0.55,
        ))

    max_count = max(data["Count"]) if len(data) else 1
    fig.update_layout(
        height=260,
        margin=dict(l=10, r=60, t=10, b=10),
        xaxis=dict(
            showgrid=True, gridcolor="#f1f5f9", zeroline=False,
            showticklabels=False,
            range=[0, max_count * 1.35 if total else 1],
        ),
        yaxis=dict(
            showgrid=False, zeroline=False,
            tickfont=dict(size=13, color="#334155", family="Inter"),
        ),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        showlegend=False, bargap=0.4,
    )
    return fig


def chart_score_buckets(df_scores):
    ranges = [
        ("Excellent (75-100)", 75, 101, "#15803d"),
        ("Good (50-74)", 50, 75, "#1e40af"),
        ("Fair (25-49)", 25, 50, "#b45309"),
        ("Poor (0-24)", 0, 25, "#b91c1c"),
    ]

    counts, labels, colors = [], [], []
    for label, lo, hi, color in ranges:
        cnt = len(df_scores[(df_scores >= lo) & (df_scores < hi)])
        labels.append(label)
        counts.append(cnt)
        colors.append(color)

    fig = go.Figure()
    for label, cnt, color in zip(labels, counts, colors):
        fig.add_trace(go.Bar(
            y=[label],
            x=[cnt],
            orientation="h",
            marker=dict(color=color, line=dict(width=0)),
            text=f"  {cnt}",
            textposition="outside",
            textfont=dict(size=13, color="#0f172a", family="Inter"),
            hovertemplate=f"<b>{label}</b><br>Candidates: {cnt}<extra></extra>",
            width=0.6,
        ))

    max_count = max(counts) if counts else 1
    fig.update_layout(
        height=260,
        margin=dict(l=10, r=50, t=10, b=10),
        xaxis=dict(
            showgrid=True, gridcolor="#f1f5f9", zeroline=False,
            showticklabels=False,
            range=[0, max_count * 1.35],
        ),
        yaxis=dict(
            showgrid=False, zeroline=False,
            tickfont=dict(size=13, color="#334155", family="Inter"),
        ),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        showlegend=False, bargap=0.4,
    )
    return fig


def render_skills_html(skills_data):
    if not skills_data:
        return '<div class="empty-state">No skills recorded yet.</div>'

    max_val = max([s["cnt"] for s in skills_data]) if skills_data else 1

    parts = ['<div class="skills-panel">']
    for s in skills_data:
        pct = (s["cnt"] / max_val * 100) if max_val else 0
        parts.append(
            '<div class="skill-row">'
            f'<div class="skill-name">{s["skill_name"]}</div>'
            '<div class="skill-bar-track">'
            f'<div class="skill-bar-fill" style="width:{pct:.0f}%"></div>'
            '</div>'
            f'<div class="skill-count">{s["cnt"]}</div>'
            '</div>'
        )
    parts.append('</div>')
    return "".join(parts)


# ------------------------------------------------------------
# Dashboard stats (cached)
# ------------------------------------------------------------
@st.cache_data(ttl=30, show_spinner=False)
def get_dashboard_stats():
    return {
        "total_candidates": fetch_one("SELECT COUNT(*) AS c FROM candidates")["c"],
        "total_resumes": fetch_one("SELECT COUNT(*) AS c FROM resumes")["c"],
        "total_jobs": fetch_one("SELECT COUNT(*) AS c FROM jobs")["c"],
        "shortlisted": fetch_one(
            "SELECT COUNT(*) AS c FROM predictions WHERE decision='Shortlisted'"
        )["c"],
        "review": fetch_one(
            "SELECT COUNT(*) AS c FROM predictions WHERE decision='Review'"
        )["c"],
        "rejected": fetch_one(
            "SELECT COUNT(*) AS c FROM predictions WHERE decision='Rejected'"
        )["c"],
        "avg_score": (fetch_one("SELECT AVG(resume_score) AS a FROM predictions") or {}).get("a") or 0,
        "recent": fetch_all("""
            SELECT c.name, j.title AS job_title, p.resume_score, p.decision
            FROM predictions p
            JOIN candidates c ON c.id = p.candidate_id
            JOIN jobs j ON j.id = p.job_id
            ORDER BY p.created_at DESC
            LIMIT 6
        """),
        "top_candidates": fetch_all("""
            SELECT c.name, p.resume_score, p.decision,
                   p.skill_match_percentage
            FROM predictions p
            JOIN candidates c ON c.id = p.candidate_id
            ORDER BY p.resume_score DESC
            LIMIT 5
        """),
        "scores": fetch_all("SELECT resume_score FROM predictions"),
        "skills": fetch_all("""
            SELECT s.skill_name, COUNT(cs.id) AS cnt
            FROM skills s
            LEFT JOIN candidate_skills cs ON cs.skill_id = s.id
            GROUP BY s.id, s.skill_name
            HAVING cnt > 0
            ORDER BY cnt DESC
            LIMIT 10
        """),
    }


# ------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------
def dashboard_home():
    user_name = html.escape(st.session_state.user.get("name", "there").split()[0])
    st.markdown(
        f"""
        <div class="dashboard-heading">
            <div>
                <div class="dashboard-eyebrow">RECRUITER WORKSPACE</div>
                <h1>Good to see you, {user_name.split()[0]}.</h1>
                <p>Your hiring pipeline, at a glance.</p>
            </div>
            <div class="dashboard-heading-note"><span class="live-dot"></span> Screening overview</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        stats = get_dashboard_stats()
    except Exception as e:
        st.error(f"Database error: {e}")
        return

    total_candidates = stats["total_candidates"]
    total_resumes = stats["total_resumes"]
    total_jobs = stats["total_jobs"]
    shortlisted = stats["shortlisted"]
    review = stats["review"]
    rejected = stats["rejected"]
    avg_score = stats["avg_score"]
    recent = stats["recent"]
    top_candidates = stats["top_candidates"]
    scores_df = stats["scores"]
    skills_data = stats["skills"]

    total_pred = shortlisted + review + rejected

    st.markdown(
        f"""
        <div class="kpi-grid dashboard-kpis">
            <div class="kpi-card accent-green">
                <div class="kpi-label">Candidates</div>
                <div class="kpi-value">{total_candidates}</div>
                <div class="kpi-sub">{total_resumes} resumes screened</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Roles tracked</div>
                <div class="kpi-value">{total_jobs}</div>
                <div class="kpi-sub">Job descriptions in your workspace</div>
            </div>
            <div class="kpi-card accent-blue">
                <div class="kpi-label">Shortlisted</div>
                <div class="kpi-value">{shortlisted}</div>
                <div class="kpi-sub">{f"{(shortlisted/total_pred*100):.0f}% of decisions" if total_pred else "No decisions yet"}</div>
            </div>
            <div class="kpi-card accent-amber">
                <div class="kpi-label">Average fit score</div>
                <div class="kpi-value">{avg_score:.0f}<span class="kpi-unit">/100</span></div>
                <div class="kpi-sub">Across {total_pred} screening decisions</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div style="height: 8px;"></div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="section-title">Decision Breakdown</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="section-subtitle">Count and share by outcome</div>',
                    unsafe_allow_html=True)

        if total_pred > 0:
            fig = chart_decision_breakdown(shortlisted, review, rejected)
            st.plotly_chart(fig, width="stretch",
                            config={"displayModeBar": False})
        else:
            st.markdown(
                '<div class="empty-state">No prediction data yet.<br>'
                'Upload resumes to see breakdown.</div>',
                unsafe_allow_html=True,
            )

    with col2:
        st.markdown('<div class="section-title">Score Distribution</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="section-subtitle">Candidates grouped by score band</div>',
                    unsafe_allow_html=True)

        if total_pred > 0 and scores_df:
            scores = pd.Series([r["resume_score"] for r in scores_df])
            fig = chart_score_buckets(scores)
            st.plotly_chart(fig, width="stretch",
                            config={"displayModeBar": False})
        else:
            st.markdown(
                '<div class="empty-state">No scores available yet.</div>',
                unsafe_allow_html=True,
            )

    col3, col4 = st.columns([1.3, 1])

    with col3:
        st.markdown('<div class="section-title">Recent Activity</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="section-subtitle">Latest resume screenings</div>',
                    unsafe_allow_html=True)

        if recent:
            rows_html = ""
            for r in recent:
                badge_class = {
                    "Shortlisted": "badge-shortlist",
                    "Review": "badge-review",
                    "Rejected": "badge-reject",
                }.get(r["decision"], "badge-review")

                rows_html += (
                    '<div class="activity-row">'
                    f'<div class="activity-name">{r["name"]}</div>'
                    f'<div class="activity-job">{r["job_title"][:32]}</div>'
                    f'<div class="activity-score">{r["resume_score"]:.1f}</div>'
                    '<div class="activity-badge">'
                    f'<span class="badge {badge_class}">{r["decision"]}</span>'
                    '</div>'
                    '</div>'
                )
            st.markdown(rows_html, unsafe_allow_html=True)
        else:
            st.markdown(
                '<div class="empty-state">No activity yet.</div>',
                unsafe_allow_html=True,
            )

    with col4:
        st.markdown('<div class="section-title">Top Candidates</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="section-subtitle">Highest scoring resumes</div>',
                    unsafe_allow_html=True)

        if top_candidates:
            rows_html = ""
            for idx, r in enumerate(top_candidates, 1):
                badge_class = {
                    "Shortlisted": "badge-shortlist",
                    "Review": "badge-review",
                    "Rejected": "badge-reject",
                }.get(r["decision"], "badge-review")

                rows_html += (
                    '<div class="activity-row">'
                    f'<div style="width:20px;color:#94a3b8;font-size:11px;font-weight:600;">{idx}</div>'
                    '<div class="activity-name" style="flex:1.5;">'
                    f'{r["name"][:18]}'
                    '<div style="font-size:11px;color:#94a3b8;font-weight:400;">'
                    f'{r["skill_match_percentage"]:.0f}% skills match'
                    '</div>'
                    '</div>'
                    f'<div class="activity-score">{r["resume_score"]:.1f}</div>'
                    '<div class="activity-badge">'
                    f'<span class="badge {badge_class}">{r["decision"][:4]}</span>'
                    '</div>'
                    '</div>'
                )
            st.markdown(rows_html, unsafe_allow_html=True)
        else:
            st.markdown(
                '<div class="empty-state">No candidates yet.</div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Most Common Skills</div>',
                unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Skills that appear most across candidates</div>',
                unsafe_allow_html=True)

    try:
        st.markdown(render_skills_html(skills_data), unsafe_allow_html=True)
    except Exception as e:
        st.warning(f"Skills panel unavailable: {e}")


def render_workspace_header():
    user = st.session_state.user or {}
    name = html.escape(user.get("name", "Recruiter"))
    role = html.escape(user.get("role", "HR")).title()
    workspace_name = "Candidate workspace" if role == "User" else "Recruiter workspace"
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.markdown(
            f"""
            <div class="workspace-brand">
                <span><b>HireSight</b><small>{workspace_name}</small></span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="workspace-account"><b>{name}</b><span>{role}</span></div>',
            unsafe_allow_html=True,
        )
        if st.button("Sign out", icon=":material/logout:", key="workspace_sign_out"):
            st.session_state.logged_in = False
            st.session_state.user = None
            st.session_state.screen = "home"
            st.rerun()


def main():
    ensure_admin_user()
    if not st.session_state.logged_in:
        if st.session_state.screen == "login":
            login_screen()
        else:
            landing_page()
        return
    if st.session_state.user.get("role") == "admin":
        pages = [
            st.Page(dashboard_home, title="Overview", icon=":material/dashboard:", default=True),
            st.Page("pages/1_Jobs.py", title="Jobs", icon=":material/work:"),
            st.Page("pages/3_Candidates.py", title="Candidates", icon=":material/groups:"),
            st.Page("pages/4_Analytics.py", title="Analytics", icon=":material/bar_chart:"),
        ]
    else:
        pages = [
            st.Page(
                "pages/2_Upload_Resume.py",
                title="Upload resume",
                icon=":material/upload_file:",
                default=True,
            ),
        ]

    page = st.navigation(pages, position="top")
    render_workspace_header()
    page.run()


if __name__ == "__main__":
    main()