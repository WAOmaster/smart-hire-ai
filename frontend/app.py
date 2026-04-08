"""SmartHire AI — Streamlit Demo Frontend.

A clean, interactive demo UI that showcases the full recruitment pipeline.
Run with: streamlit run frontend/app.py
"""

import streamlit as st
import httpx
import json
import time

API_BASE = "http://localhost:8000"

# ── Page Config ───────────────────────────────────────────────
st.set_page_config(
    page_title="SmartHire AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom Styling ────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0a0e1a; }
    .main-header {
        background: linear-gradient(135deg, #1a237e, #0d47a1);
        padding: 30px;
        border-radius: 16px;
        margin-bottom: 24px;
        text-align: center;
    }
    .main-header h1 {
        background: linear-gradient(135deg, #4285F4, #34A853, #FBBC04, #EA4335);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 42px;
        margin: 0;
    }
    .main-header p { color: #9fa8da; font-size: 16px; }
    .metric-card {
        background: #1a1a2e;
        border: 1px solid #ffffff15;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
    }
    .stage-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 13px;
        font-weight: 600;
    }
    .audit-entry {
        background: #ffffff08;
        border-left: 3px solid #4285F4;
        padding: 12px 16px;
        margin: 8px 0;
        border-radius: 0 8px 8px 0;
    }
</style>
""", unsafe_allow_html=True)


# ── Header ────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🎯 SmartHire AI</h1>
    <p>Skill-First, Transparent Multi-Agent Recruitment System</p>
</div>
""", unsafe_allow_html=True)


# ── Sidebar Navigation ───────────────────────────────────────
page = st.sidebar.radio(
    "Navigation",
    ["📋 Create Job", "📄 Upload Candidates", "🚀 Run Pipeline", "📊 Dashboard", "🔍 Audit Trail"],
)


# ── Helper Functions ──────────────────────────────────────────

def api_get(path: str):
    try:
        r = httpx.get(f"{API_BASE}{path}", timeout=60)
        return r.json()
    except Exception as e:
        st.error(f"API Error: {e}")
        return None


def api_post(path: str, data: dict = None):
    try:
        r = httpx.post(f"{API_BASE}{path}", json=data, timeout=120)
        return r.json()
    except Exception as e:
        st.error(f"API Error: {e}")
        return None


# ── Page: Create Job ──────────────────────────────────────────

if page == "📋 Create Job":
    st.header("Create Job Posting")

    with st.form("create_job"):
        col1, col2 = st.columns(2)

        with col1:
            title = st.text_input("Job Title", "Senior Backend Engineer")
            description = st.text_area(
                "Job Description",
                "We're looking for a Senior Backend Engineer to build scalable APIs and microservices. "
                "You'll work with Python, FastAPI, and Google Cloud Platform to deliver high-performance systems."
            )
            interviewer_email = st.text_input("Interviewer Email", "")

        with col2:
            required_skills = st.text_input(
                "Required Skills (comma-separated)",
                "Python, FastAPI, GCP, PostgreSQL, Docker"
            )
            nice_to_have = st.text_input(
                "Nice-to-Have Skills (comma-separated)",
                "Kubernetes, Terraform, GraphQL"
            )
            experience_min = st.number_input("Min Experience (years)", 0, 20, 3)
            assessment_type = st.selectbox(
                "Assessment Type",
                ["coding_challenge", "system_design", "case_study", "problem_solving"]
            )

        submitted = st.form_submit_button("Create Job", use_container_width=True)

        if submitted:
            result = api_post("/api/jobs", {
                "title": title,
                "description": description,
                "required_skills": [s.strip() for s in required_skills.split(",")],
                "nice_to_have": [s.strip() for s in nice_to_have.split(",")],
                "experience_min": experience_min,
                "assessment_type": assessment_type,
                "interviewer_email": interviewer_email,
            })
            if result:
                st.success(f"✅ Job created! ID: `{result['job']['id']}`")
                st.session_state["current_job_id"] = result["job"]["id"]

    # Show existing jobs
    st.divider()
    st.subheader("Existing Jobs")
    jobs = api_get("/api/jobs")
    if jobs and jobs.get("jobs"):
        for job in jobs["jobs"]:
            with st.expander(f"🏢 {job['title']} — `{job['id']}`"):
                st.write(f"**Skills:** {', '.join(job['required_skills'])}")
                st.write(f"**Experience:** {job['experience_min']}+ years")
                st.write(f"**Assessment:** {job['assessment_type']}")
                if st.button(f"Select this job", key=f"select_{job['id']}"):
                    st.session_state["current_job_id"] = job["id"]
                    st.success(f"Selected: {job['title']}")


# ── Page: Upload Candidates ───────────────────────────────────

elif page == "📄 Upload Candidates":
    st.header("Upload Candidates")

    job_id = st.text_input("Job ID", st.session_state.get("current_job_id", ""))

    # Sample resumes for demo
    SAMPLE_RESUMES = {
        "Alex Chen — Strong Match": {
            "name": "Alex Chen",
            "email": "alex.chen@email.com",
            "resume": """ALEX CHEN
Senior Software Engineer | alex.chen@email.com

EXPERIENCE:
Senior Backend Engineer — Google Cloud (2020-Present)
- Built high-throughput APIs handling 1M+ requests/day using Python and FastAPI
- Designed microservice architecture on GCP (Cloud Run, Pub/Sub, Firestore)
- Led migration from monolith to microservices, reducing latency by 60%
- Implemented CI/CD pipelines with Docker and Kubernetes

Backend Developer — Stripe (2017-2020)
- Developed payment processing APIs using Python and PostgreSQL
- Built real-time fraud detection pipeline processing 10K events/sec
- Contributed to open-source SDK libraries

SKILLS: Python, FastAPI, GCP, PostgreSQL, Docker, Kubernetes, Terraform, GraphQL, Redis, gRPC
EDUCATION: BSc Computer Science, Stanford University (2017)"""
        },
        "Maria Santos — Moderate Match": {
            "name": "Maria Santos",
            "email": "maria.santos@email.com",
            "resume": """MARIA SANTOS
Full Stack Developer | maria.santos@email.com

EXPERIENCE:
Full Stack Developer — Shopify (2021-Present)
- Built e-commerce features using React and Node.js
- Managed PostgreSQL databases with complex queries
- Deployed applications on AWS using Docker
- Worked with REST APIs and some GraphQL

Junior Developer — Local Startup (2019-2021)
- Developed web applications using Django and Python
- Built basic CRUD APIs

SKILLS: Python, JavaScript, React, Node.js, PostgreSQL, Docker, AWS, Django, REST APIs
EDUCATION: BSc Information Technology, University of Toronto (2019)"""
        },
        "Jordan Blake — Weak Match (Inconsistencies)": {
            "name": "Jordan Blake",
            "email": "jordan.blake@email.com",
            "resume": """JORDAN BLAKE
10x Engineer | jordan.blake@email.com

EXPERIENCE:
Lead Architect — Self-Employed (2023-Present)
- Architected systems handling billions of requests
- Expert in all programming languages and frameworks
- 15 years of experience with Kubernetes and cloud-native architectures

Intern — Small Agency (2022-2023)
- Helped with website updates using WordPress

SKILLS: Python, Java, Go, Rust, C++, Kubernetes, Terraform, AWS, GCP, Azure, Docker, every database ever
EDUCATION: BSc Computer Science, MIT (2022)
- Claims 15 years Kubernetes experience but graduated in 2022
- Self-described "10x Engineer" with internship as most recent role"""
        },
    }

    st.subheader("Quick Demo: Upload Sample Resumes")
    cols = st.columns(3)
    for idx, (label, data) in enumerate(SAMPLE_RESUMES.items()):
        with cols[idx]:
            if st.button(f"📄 {label}", use_container_width=True):
                if not job_id:
                    st.error("Please enter a Job ID first")
                else:
                    result = api_post("/api/candidates", {
                        "name": data["name"],
                        "email": data["email"],
                        "resume_text": data["resume"],
                        "job_id": job_id,
                    })
                    if result:
                        st.success(f"✅ {data['name']} uploaded! ID: `{result['candidate']['id']}`")

    st.divider()
    st.subheader("Manual Upload")
    with st.form("upload_candidate"):
        name = st.text_input("Candidate Name")
        email = st.text_input("Candidate Email")
        resume = st.text_area("Paste Resume Text", height=200)

        if st.form_submit_button("Upload Candidate", use_container_width=True):
            if name and email and resume and job_id:
                result = api_post("/api/candidates", {
                    "name": name, "email": email,
                    "resume_text": resume, "job_id": job_id,
                })
                if result:
                    st.success(f"✅ Uploaded! ID: `{result['candidate']['id']}`")


# ── Page: Run Pipeline ────────────────────────────────────────

elif page == "🚀 Run Pipeline":
    st.header("Run Recruitment Pipeline")

    job_id = st.text_input("Job ID", st.session_state.get("current_job_id", ""))

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Run for Single Candidate")
        candidate_id = st.text_input("Candidate ID")
        if st.button("▶️ Run Pipeline", use_container_width=True):
            if candidate_id:
                with st.spinner("🤖 Agents working... Screen → Assess → Audit → Schedule → Notify"):
                    result = api_post(f"/api/pipeline/run/{candidate_id}")
                if result:
                    st.success(f"Pipeline complete! Status: **{result.get('final_status', 'unknown')}**")
                    with st.expander("Full Pipeline Results"):
                        st.json(result)

    with col2:
        st.subheader("Run Batch (All Candidates)")
        if st.button("🚀 Run Batch Pipeline", use_container_width=True):
            if job_id:
                with st.spinner("🤖 Processing all candidates... This may take a minute."):
                    result = api_post(f"/api/pipeline/run-batch/{job_id}")
                if result:
                    st.success(f"Batch complete! Processed: {result.get('total_processed', 0)} candidates")
                    with st.expander("Batch Results"):
                        st.json(result)

    # Individual agent controls
    st.divider()
    st.subheader("Run Individual Agents")
    agent_candidate_id = st.text_input("Candidate ID for agent", key="agent_cid")

    agent_cols = st.columns(4)
    with agent_cols[0]:
        if st.button("📄 Screen", use_container_width=True) and agent_candidate_id:
            with st.spinner("Screening..."):
                r = api_post(f"/api/agents/screen/{agent_candidate_id}")
            st.json(r) if r else None

    with agent_cols[1]:
        if st.button("🎯 Assess", use_container_width=True) and agent_candidate_id:
            with st.spinner("Generating assessment..."):
                r = api_post(f"/api/agents/assess/{agent_candidate_id}")
            st.json(r) if r else None

    with agent_cols[2]:
        if st.button("⚖️ Bias Audit", use_container_width=True) and agent_candidate_id:
            with st.spinner("Auditing for bias..."):
                r = api_post(f"/api/agents/bias-audit/{agent_candidate_id}")
            st.json(r) if r else None

    with agent_cols[3]:
        if st.button("📊 Pipeline Audit", use_container_width=True) and job_id:
            with st.spinner("Auditing full pipeline..."):
                r = api_get(f"/api/agents/bias-audit/pipeline/{job_id}")
            st.json(r) if r else None


# ── Page: Dashboard ───────────────────────────────────────────

elif page == "📊 Dashboard":
    st.header("Pipeline Dashboard")

    job_id = st.text_input("Job ID", st.session_state.get("current_job_id", ""))

    if job_id:
        dashboard = api_get(f"/api/dashboard/{job_id}")

        if dashboard:
            # Job info
            job = dashboard["job"]
            st.subheader(f"🏢 {job['title']}")
            st.caption(f"Skills: {', '.join(job['required_skills'])}")

            # Metrics row
            stats = dashboard["stats"]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Candidates", stats["total"])
            m2.metric("Avg Screening Score", stats.get("avg_screening_score", "—"))
            m3.metric("Avg Assessment Score", stats.get("avg_assessment_score", "—"))
            scheduled = stats.get("stages", {}).get("scheduled", 0)
            m4.metric("Interviews Scheduled", scheduled)

            # Pipeline funnel
            st.subheader("Pipeline Funnel")
            stages = stats.get("stages", {})
            stage_order = ["uploaded", "screened", "assessed", "scheduled", "rejected"]
            funnel_data = {s: stages.get(s, 0) for s in stage_order}

            for stage, count in funnel_data.items():
                bar_len = max(count * 20, 0)
                color = "#4caf50" if stage != "rejected" else "#ef5350"
                st.markdown(
                    f'<div style="display:flex;align-items:center;gap:12px;margin:4px 0;">'
                    f'<div style="width:120px;color:#8b95a8;text-align:right;">{stage.title()}</div>'
                    f'<div style="background:{color};height:24px;width:{bar_len}px;border-radius:4px;"></div>'
                    f'<span style="color:#e0e6f0;">{count}</span></div>',
                    unsafe_allow_html=True
                )

            # Leaderboard
            st.divider()
            st.subheader("Candidate Leaderboard")
            for rank, c in enumerate(dashboard.get("leaderboard", []), 1):
                medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"#{rank}"
                score_display = c.get("overall_score") or c.get("screening_score") or "—"
                bias_flag = " ⚠️" if c.get("bias_flags") else ""

                st.markdown(
                    f"**{medal} {c['name']}** — Score: `{score_display}` "
                    f"| Stage: `{c['stage']}`{bias_flag}"
                )


# ── Page: Audit Trail ─────────────────────────────────────────

elif page == "🔍 Audit Trail":
    st.header("Transparency Audit Trail")
    st.caption("Every decision is traceable. Every score has a reason.")

    candidate_id = st.text_input("Candidate ID")

    if candidate_id:
        audit = api_get(f"/api/candidates/{candidate_id}/audit")

        if audit:
            # Header
            st.subheader(f"📋 {audit['name']}")

            col1, col2, col3 = st.columns(3)
            col1.metric("Pipeline Stage", audit["pipeline_stage"])
            col2.metric("Screening Score", audit["scores"].get("screening", "—"))
            col3.metric("Assessment Score", audit["scores"].get("assessment", "—"))

            # Bias flags
            if audit.get("bias_flags"):
                st.warning(f"⚠️ Bias flags detected: {', '.join(audit['bias_flags'])}")
            else:
                st.success("✅ No bias flags detected")

            # Audit timeline
            st.divider()
            st.subheader("Decision Timeline")

            for entry in audit.get("audit_trail", []):
                agent_emoji = {
                    "screener": "📄",
                    "assessor": "🎯",
                    "bias_auditor": "⚖️",
                    "scheduler": "📅",
                    "communicator": "✉️",
                }.get(entry["agent"], "🤖")

                bias_badge = ""
                if entry.get("bias_flags"):
                    bias_badge = f" | ⚠️ Flags: {', '.join(entry['bias_flags'])}"

                score_badge = ""
                if entry.get("score") is not None:
                    score_badge = f" | Score: **{entry['score']}**"

                st.markdown(
                    f'<div class="audit-entry">'
                    f'<strong>{agent_emoji} {entry["agent"].title()} Agent</strong> — {entry["action"]}'
                    f'{score_badge}{bias_badge}<br/>'
                    f'<em style="color:#9fa8da;">{entry["reasoning"]}</em><br/>'
                    f'<small style="color:#546e7a;">{entry["timestamp"]}</small>'
                    f'</div>',
                    unsafe_allow_html=True
                )
