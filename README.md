# HireSight

**AI-assisted resume screening for structured, explainable hiring workflows.**

HireSight helps recruiting teams compare applicant resumes against role requirements, review relevant skills and experience, and organize follow-up. It provides screening signals for human review; it does not make final hiring decisions.

## Product Capabilities

- **Role management:** Create job profiles with required skills and experience expectations.
- **Resume intake:** Submit PDF or DOCX resumes against an open role.
- **Candidate screening:** Extract skills and keywords, compare resume content with the job description, and calculate a fit score.
- **Explainable recommendations:** See matched requirements, skill gaps, role, fit score, and the reason for each pipeline status.
- **Recruiter workspace:** Review candidates by role and status, manage jobs, and explore screening analytics.
- **Role-based access:** User accounts submit resumes; admin accounts manage roles and review the candidate pipeline.
- **Persistent storage:** Use SQLite for local evaluation or configure MySQL for a shared environment.

## Recommendation Rules

Recommendations combine the required-skill match with the model's fit score:

| Condition | Pipeline status |
| --- | --- |
| Skills match is below 80% | Rejected |
| Skills match is at least 80% and fit score is at least 75/100 | Shortlisted |
| Skills match is at least 80% and fit score is below 75/100 | Needs review |

Recruiters should review the original resume and role context before making a decision. A screening score should not be used as the sole basis for hiring or rejection.

## Technology

- Python 3.12
- Streamlit
- SQLite / SQLAlchemy, with optional MySQL via PyMySQL
- scikit-learn, TF-IDF, and resume skill extraction
- PyMuPDF and python-docx for PDF and DOCX text extraction

## Quick Start

### 1. Create a virtual environment

PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Start the application

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`. On its first run, the app initializes the local database, seeds sample records, and trains the screening model if model artifacts are missing. Initial model training can take a short while.

## Demo Access

The local demo database is seeded with two accounts:

| Workspace | Username / email | Password |
| --- | --- | --- |
| Admin | `amritesh` | `amritesh@24` |
| User | `demo.user@hiresight.local` | `User@12345` |

These are evaluation credentials, not production credentials. Replace or disable demo accounts before deploying the application to a public or shared environment. User passwords are stored as bcrypt hashes.

## Database Configuration

Without a `.env` file, HireSight uses a local SQLite database at `resume_screening.db`. The app creates its schema and demo data automatically.

To use MySQL, copy `.env.example` to `.env`, set `DATABASE_URL` to your MySQL connection string, then restart the app. Keep `.env` and all database credentials private; never commit them.

## Repository Data Policy

The local database and uploaded resumes may contain personal information and are excluded from version control. Keep `resume_screening.db`, `.env`, and files in `uploads/` local to your environment. Use synthetic data when sharing screenshots or test results.

## Project Structure

```text
app.py                         Streamlit entry point, authentication, and overview
pages/1_Jobs.py                Job management
pages/2_Upload_Resume.py       User resume submission and screening
pages/3_Candidates.py          Admin candidate pipeline and review
pages/4_Analytics.py           Screening analytics
services/                      Database, parsing, feature, and prediction logic
ml/train_model.py              Model training workflow
dataset/                       Training data
assets/style.css               Shared application styling
```