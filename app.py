"""
app.py
Streamlit Student Performance & Marks Management System.

Run with:  streamlit run app.py

Roles:
  - admin   : manage subjects, manage careers/cutoffs, view performance charts
  - teacher : add students under a stream, enter marks per term, see AI
              career-readiness insight, download reports
"""

import streamlit as st
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import database as db
import ai_advisor
import pdf_report

st.set_page_config(page_title="Student Performance System", page_icon="🎓", layout="wide")
db.init_db()

# ---------------------------------------------------------------------------
# Modern UI styling
# ---------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* App background */
.stApp {
    background: linear-gradient(180deg, #f6f8fc 0%, #eef1f8 100%);
}

/* Hide default Streamlit chrome clutter */
#MainMenu, header[data-testid="stHeader"] {
    background: transparent;
}
footer {visibility: hidden;}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1f2a44 0%, #161d33 100%);
}
section[data-testid="stSidebar"] * {
    color: #f1f3fb !important;
}
section[data-testid="stSidebar"] .stRadio > label {
    font-weight: 500;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.15);
}

/* Headings */
h1, h2, h3 {
    font-family: 'Poppins', sans-serif;
    font-weight: 600;
    color: #1f2a44;
}

/* Card-style containers (forms, expanders) */
div[data-testid="stForm"] {
    background: #ffffff;
    padding: 1.4rem 1.6rem;
    border-radius: 16px;
    box-shadow: 0 4px 18px rgba(31, 42, 68, 0.08);
    border: 1px solid #ecedf5;
}

div[data-testid="stExpander"] {
    background: #ffffff;
    border-radius: 14px;
    border: 1px solid #ecedf5;
    box-shadow: 0 2px 10px rgba(31, 42, 68, 0.05);
    margin-bottom: 0.6rem;
}

/* Buttons */
.stButton > button, .stFormSubmitButton > button {
    background: linear-gradient(135deg, #4C72B0 0%, #3a5a92 100%);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.5rem 1.2rem;
    font-weight: 600;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.stButton > button:hover, .stFormSubmitButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(76, 114, 176, 0.35);
    color: white;
}

/* Download buttons get a contrasting accent */
.stDownloadButton > button {
    background: linear-gradient(135deg, #2fa66b 0%, #1f7a4d 100%);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 600;
}
.stDownloadButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(47, 166, 107, 0.35);
}

/* Metrics */
div[data-testid="stMetric"] {
    background: #ffffff;
    border-radius: 14px;
    padding: 0.8rem 1rem;
    border: 1px solid #ecedf5;
    box-shadow: 0 2px 10px rgba(31, 42, 68, 0.05);
}

/* Dataframes / tables */
div[data-testid="stDataFrame"], div[data-testid="stTable"] {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid #ecedf5;
}

/* Tabs */
button[data-baseweb="tab"] {
    font-weight: 600;
    border-radius: 10px 10px 0 0;
}

/* Info/success/warning boxes */
div[data-testid="stAlert"] {
    border-radius: 12px;
}

/* App title banner */
.app-banner {
    background: linear-gradient(135deg, #4C72B0 0%, #2c3e6b 100%);
    padding: 1.6rem 2rem;
    border-radius: 18px;
    color: white;
    margin-bottom: 1.2rem;
    box-shadow: 0 8px 24px rgba(31, 42, 68, 0.18);
}
.app-banner h1 {
    color: white !important;
    margin: 0;
    font-size: 1.8rem;
}
.app-banner p {
    color: #d7e0f5;
    margin: 0.2rem 0 0 0;
}

/* Login card */
.login-card {
    background: #ffffff;
    border-radius: 20px;
    padding: 2.2rem 2.4rem;
    box-shadow: 0 12px 32px rgba(31, 42, 68, 0.12);
    border: 1px solid #ecedf5;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------
if "user" not in st.session_state:
    st.session_state.user = None


def logout():
    st.session_state.user = None
    st.rerun()


def login_screen():
    st.markdown(
        """
        <div class="app-banner" style="text-align:center;">
            <h1>🎓 Student Performance & Marks System</h1>
            <p>Login as Admin or Counselling Teacher to continue</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        with st.form("login_form"):
            st.markdown("#### 🔐 Sign in")
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)

            if submitted:
                user = db.verify_login(username.strip(), password)
                if user:
                    st.session_state.user = dict(user)
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
        st.markdown('</div>', unsafe_allow_html=True)

        with st.expander("Demo credentials"):
            st.write("**Admin** — username: `admin`, password: `admin123`")
            st.write("**Teacher** — username: `teacher`, password: `teacher123`")
            st.caption("Please change these after first login (Admin > Manage Users not included in this demo; edit directly in DB).")


# ---------------------------------------------------------------------------
# ADMIN DASHBOARD
# ---------------------------------------------------------------------------
def admin_dashboard():
    st.sidebar.markdown(
        f"""
        <div style="text-align:center; padding: 0.6rem 0 1rem 0;">
            <div style="font-size:2.2rem;">🛡️</div>
            <div style="font-weight:600; font-size:1.05rem;">{st.session_state.user['full_name']}</div>
            <div style="opacity:0.7; font-size:0.85rem;">Role: Admin</div>
        </div>
        <hr/>
        """,
        unsafe_allow_html=True,
    )
    page = st.sidebar.radio("Navigate", [
        "📚 Manage Subjects",
        "🎯 Manage Careers & Cutoffs",
        "📊 Student Performance Charts",
        "👥 All Students",
    ])
    st.sidebar.markdown("<br/>", unsafe_allow_html=True)
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        logout()

    st.markdown(
        """
        <div class="app-banner">
            <h1>🛡️ Admin Dashboard</h1>
            <p>Manage subjects, career dreams & cutoffs, and review student performance</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    streams = db.get_streams()
    stream_names = [s["name"] for s in streams]

    if page == "📚 Manage Subjects":
        st.header("📚 Manage Subjects")
        chosen_stream = st.selectbox("Stream", stream_names)
        stream_id = db.get_stream_id(chosen_stream)

        with st.form("add_subject_form"):
            new_subject = st.text_input("New subject name")
            if st.form_submit_button("Add Subject"):
                if new_subject.strip():
                    db.add_subject(new_subject.strip(), stream_id)
                    st.success(f"Added '{new_subject}' to {chosen_stream}.")
                    st.rerun()

        subs = db.get_subjects_by_stream(stream_id)
        st.subheader(f"Subjects in {chosen_stream}")
        if not subs:
            st.info("No subjects yet for this stream.")
        else:
            for sub in subs:
                with st.expander(f"{sub['name']}"):
                    col1, col2 = st.columns([3, 1])

                    # --- Update ---
                    with col1:
                        with st.form(f"edit_subject_{sub['id']}"):
                            edited_name = st.text_input("Subject name", value=sub["name"], key=f"name_{sub['id']}")
                            if st.form_submit_button("💾 Save Changes"):
                                if edited_name.strip():
                                    db.update_subject(sub["id"], edited_name.strip())
                                    st.success("Subject updated.")
                                    st.rerun()

                    # --- Delete ---
                    with col2:
                        marks_count, cutoff_count = db.subject_usage_counts(sub["id"])
                        confirm_key = f"confirm_del_subj_{sub['id']}"
                        if marks_count or cutoff_count:
                            st.caption(f"⚠️ Used in {marks_count} marks, {cutoff_count} cutoffs")
                        if st.checkbox("Confirm delete", key=confirm_key):
                            if st.button("🗑️ Delete Subject", key=f"del_subj_{sub['id']}"):
                                db.delete_subject(sub["id"], cascade=True)
                                st.success(f"Deleted '{sub['name']}' and any related marks/cutoffs.")
                                st.rerun()

    elif page == "🎯 Manage Careers & Cutoffs":
        st.header("🎯 Manage Career Dreams & Minimum Cutoffs")

        tab_view, tab_add, tab_update, tab_delete = st.tabs(
            ["📋 View All Careers", "➕ Add Career", "✏️ Update Career", "🗑️ Delete Career"]
        )

        # ----------------------- VIEW (all streams) -----------------------
        with tab_view:
            all_careers = db.get_all_careers()
            if not all_careers:
                st.info("No careers added yet.")
            else:
                df = pd.DataFrame(all_careers).rename(columns={
                    "name": "Career", "stream_name": "Stream",
                    "cutoff_count": "Subjects with Cutoffs", "student_count": "Students Assigned",
                })
                st.dataframe(df[["Career", "Stream", "Subjects with Cutoffs", "Students Assigned"]],
                             use_container_width=True, hide_index=True)

                st.markdown("##### Drill into a career's cutoffs")
                career_options = {f"{c['name']} ({c['stream_name']})": c for c in all_careers}
                chosen_view = st.selectbox("Select a career", list(career_options.keys()), key="view_career_select")
                view_career = career_options[chosen_view]
                cutoff_rows = db.get_career_cutoffs(view_career["id"])
                if cutoff_rows:
                    st.table(pd.DataFrame(cutoff_rows)[["subject_name", "min_marks"]]
                              .rename(columns={"subject_name": "Subject", "min_marks": "Minimum Cutoff"}))
                else:
                    st.caption("No cutoffs set yet for this career.")

        # ----------------------------- ADD ---------------------------------
        with tab_add:
            chosen_stream = st.selectbox("Stream", stream_names, key="add_career_stream")
            stream_id = db.get_stream_id(chosen_stream)
            subs = db.get_subjects_by_stream(stream_id)

            if not subs:
                st.warning("Add subjects for this stream first (see Manage Subjects).")
            else:
                career_name = st.text_input("Career dream name (e.g. Doctor, Software Engineer)", key="add_career_name")
                st.caption(
                    "Since students in the same stream can take different subject combinations, "
                    "pick only the subjects that actually matter for this career."
                )
                subj_options = {sub["name"]: sub["id"] for sub in subs}
                selected_names = st.multiselect(
                    "Subjects required for this career", list(subj_options.keys()), key="add_career_subjects"
                )

                with st.form("add_career_form"):
                    cutoffs = {}
                    if selected_names:
                        st.write("Set the **minimum cutoff mark** for each selected subject:")
                        cols = st.columns(2)
                        for i, name in enumerate(selected_names):
                            sub_id = subj_options[name]
                            with cols[i % 2]:
                                cutoffs[sub_id] = st.number_input(
                                    f"{name} cutoff", min_value=0, max_value=100, value=50, key=f"cutoff_{sub_id}"
                                )
                    else:
                        st.info("Select at least one subject above to set its cutoff.")

                    if st.form_submit_button("➕ Save Career & Cutoffs"):
                        if not career_name.strip():
                            st.error("Career name is required.")
                        elif not cutoffs:
                            st.error("Select at least one subject and set its cutoff.")
                        else:
                            db.add_career(career_name.strip(), stream_id, cutoffs)
                            st.success(f"Saved career '{career_name}' with cutoffs for {len(cutoffs)} subject(s).")
                            st.rerun()

        # ---------------------------- UPDATE --------------------------------
        with tab_update:
            chosen_stream_u = st.selectbox("Stream", stream_names, key="update_career_stream")
            stream_id_u = db.get_stream_id(chosen_stream_u)
            subs_u = db.get_subjects_by_stream(stream_id_u)
            careers_u = db.get_careers_by_stream(stream_id_u)

            if not careers_u:
                st.info(f"No careers in {chosen_stream_u} yet. Add one first.")
            elif not subs_u:
                st.warning("Add subjects for this stream first.")
            else:
                career_to_edit = st.selectbox(
                    "Select career to update", [c["name"] for c in careers_u], key="update_career_select"
                )
                c = next(c for c in careers_u if c["name"] == career_to_edit)
                cutoff_rows = db.get_career_cutoffs(c["id"])
                existing_cutoffs = {r["subject_id"]: r["min_marks"] for r in cutoff_rows}

                edited_name = st.text_input("Career name", value=c["name"], key=f"name_field_{c['id']}")
                st.caption(
                    "Add or remove subjects below to match what this career actually requires "
                    "(students in this stream may take different subject combinations)."
                )
                subj_options_u = {sub["name"]: sub["id"] for sub in subs_u}
                current_names = [sub["name"] for sub in subs_u if sub["id"] in existing_cutoffs]
                selected_names_u = st.multiselect(
                    "Subjects required for this career",
                    list(subj_options_u.keys()),
                    default=current_names,
                    key=f"update_subjects_{c['id']}",
                )

                with st.form(f"edit_career_{c['id']}"):
                    new_cutoffs = {}
                    if selected_names_u:
                        st.write("Minimum cutoff marks:")
                        cols = st.columns(2)
                        for i, name in enumerate(selected_names_u):
                            sub_id = subj_options_u[name]
                            with cols[i % 2]:
                                new_cutoffs[sub_id] = st.number_input(
                                    f"{name}",
                                    min_value=0, max_value=100,
                                    value=int(existing_cutoffs.get(sub_id, 50)),
                                    key=f"edit_cutoff_{c['id']}_{sub_id}",
                                )
                    else:
                        st.info("Select at least one subject above.")

                    if st.form_submit_button("💾 Save Changes"):
                        if not edited_name.strip():
                            st.error("Career name is required.")
                        elif not new_cutoffs:
                            st.error("Select at least one subject and set its cutoff.")
                        else:
                            db.update_career(c["id"], edited_name.strip(), new_cutoffs, replace=True)
                            st.success(f"Career updated with cutoffs for {len(new_cutoffs)} subject(s).")
                            st.rerun()

        # ---------------------------- DELETE --------------------------------
        with tab_delete:
            chosen_stream_d = st.selectbox("Stream", stream_names, key="delete_career_stream")
            stream_id_d = db.get_stream_id(chosen_stream_d)
            careers_d = db.get_careers_by_stream(stream_id_d)

            if not careers_d:
                st.info(f"No careers in {chosen_stream_d} yet.")
            else:
                career_to_delete = st.selectbox(
                    "Select career to delete", [c["name"] for c in careers_d], key="delete_career_select"
                )
                c = next(c for c in careers_d if c["name"] == career_to_delete)
                student_count = db.career_usage_counts(c["id"])
                if student_count:
                    st.warning(
                        f"⚠️ '{c['name']}' is assigned to {student_count} student(s). "
                        "Deleting it will clear their career dream (set to none)."
                    )
                confirm = st.checkbox(f"Confirm delete '{c['name']}'", key=f"confirm_del_career_{c['id']}")
                if st.button("🗑️ Delete Career", disabled=not confirm, key=f"del_career_{c['id']}"):
                    db.delete_career(c["id"], cascade=True)
                    st.success(f"Deleted career '{c['name']}'.")
                    st.rerun()

    elif page == "📊 Student Performance Charts":
        st.header("📊 Student Performance Charts")
        students = db.get_all_students()
        if not students:
            st.info("No students added yet.")
            return

        options = {f"{s['reg_no']} - {s['name']} ({s['stream_name']})": s for s in students}
        chosen = st.selectbox("Select Student", list(options.keys()))
        student = options[chosen]
        render_student_chart_and_ai(student)

    elif page == "👥 All Students":
        st.header("👥 All Students")
        students = db.get_all_students()
        if students:
            st.dataframe(
                pd.DataFrame(students)[["reg_no", "name", "stream_name", "career_name"]],
                use_container_width=True, hide_index=True,
            )
        else:
            st.info("No students yet.")


# ---------------------------------------------------------------------------
# Shared: AI chart + insight block (used by both admin & teacher)
# ---------------------------------------------------------------------------
def render_student_chart_and_ai(student, year_filter=None):
    marks_rows = db.get_marks_for_student(student["reg_no"], year=year_filter)
    if not marks_rows:
        st.info("No marks recorded yet for this student.")
        return None, None

    avg_marks = ai_advisor.average_marks_by_subject(marks_rows)

    st.subheader("Average Marks by Subject")
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.bar(list(avg_marks.keys()), list(avg_marks.values()), color="#4C72B0")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Marks")
    plt.xticks(rotation=20, ha="right")
    st.pyplot(fig)

    ai_plan, ai_summary = None, None
    if student.get("career_id"):
        cutoffs = db.get_career_cutoffs(student["career_id"])
        if cutoffs:
            ai_plan = ai_advisor.build_improvement_plan(avg_marks, cutoffs)
            ai_summary = ai_advisor.overall_summary(ai_plan)

            st.subheader(f"🤖 AI Career-Readiness Insight — {student.get('career_name', '')}")
            st.info(ai_summary)

            fig2, ax2 = plt.subplots(figsize=(7, 3.5))
            labels = [p["subject"] for p in ai_plan]
            x = range(len(labels))
            width = 0.35
            ax2.bar([i - width / 2 for i in x], [p["current"] for p in ai_plan], width,
                    label="Student Marks", color="#4C72B0")
            ax2.bar([i + width / 2 for i in x], [p["cutoff"] for p in ai_plan], width,
                    label="Minimum Cutoff", color="#DD8452")
            ax2.set_xticks(list(x))
            ax2.set_xticklabels(labels, rotation=20, ha="right")
            ax2.set_ylim(0, 100)
            ax2.legend()
            st.pyplot(fig2)

            for p in ai_plan:
                icon = {"On Track": "✅", "Almost There": "🟡", "Needs Improvement": "🟠", "Critical": "🔴"}[p["status"]]
                st.write(f"{icon} **{p['subject']}** — {p['message']}")
        else:
            st.warning("No cutoffs configured yet for this student's career dream.")
    else:
        st.caption("No career dream assigned to this student yet.")

    return ai_plan, ai_summary


# ---------------------------------------------------------------------------
# TEACHER DASHBOARD
# ---------------------------------------------------------------------------
def teacher_dashboard():
    st.sidebar.markdown(
        f"""
        <div style="text-align:center; padding: 0.6rem 0 1rem 0;">
            <div style="font-size:2.2rem;">🧑‍🏫</div>
            <div style="font-weight:600; font-size:1.05rem;">{st.session_state.user['full_name']}</div>
            <div style="opacity:0.7; font-size:0.85rem;">Role: Counselling Teacher</div>
        </div>
        <hr/>
        """,
        unsafe_allow_html=True,
    )
    page = st.sidebar.radio("Navigate", [
        "➕ Add / Update Student",
        "📝 Enter Marks",
        "📊 Performance & AI Insight",
        "⬇️ Downloadable Reports",
    ])
    st.sidebar.markdown("<br/>", unsafe_allow_html=True)
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        logout()

    st.markdown(
        """
        <div class="app-banner">
            <h1>🧑‍🏫 Teacher Dashboard</h1>
            <p>Add students, record marks per term, and track AI career-readiness insight</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    streams = db.get_streams()
    stream_names = [s["name"] for s in streams]

    if page == "➕ Add / Update Student":
        st.header("➕ Add / Update Student")
        with st.form("student_form"):
            reg_no = st.text_input("Student Registration Number")
            name = st.text_input("Student Name")
            stream_choice = st.selectbox("Stream", stream_names)
            stream_id = db.get_stream_id(stream_choice)
            careers = db.get_careers_by_stream(stream_id)
            career_choice = st.selectbox(
                "Career Dream", ["-- none --"] + [c["name"] for c in careers]
            )
            if st.form_submit_button("Save Student"):
                if reg_no.strip() and name.strip():
                    career_id = None
                    if career_choice != "-- none --":
                        career_id = next(c["id"] for c in careers if c["name"] == career_choice)
                    db.upsert_student(reg_no.strip(), name.strip(), stream_id, career_id)
                    st.success(f"Saved student {name} ({reg_no}).")
                else:
                    st.error("Registration number and name are required.")

    elif page == "📝 Enter Marks":
        st.header("📝 Enter Marks (per Term)")
        students = db.get_all_students()
        if not students:
            st.info("Add a student first.")
            return

        options = {f"{s['reg_no']} - {s['name']} ({s['stream_name']})": s for s in students}
        chosen = st.selectbox("Select Student", list(options.keys()))
        student = options[chosen]

        col1, col2 = st.columns(2)
        term = col1.selectbox("Term", [1, 2, 3])
        year = col2.number_input("Year", min_value=2000, max_value=2100, value=2026, step=1)

        subjects = db.get_subjects_by_stream(student["stream_id"])
        if not subjects:
            st.warning("No subjects configured for this stream. Ask Admin to add subjects.")
            return

        # pre-fill existing marks if present
        existing = {
            m["subject_id"]: m["marks"]
            for m in db.get_marks_for_student(student["reg_no"], year=year)
            if m["term"] == term
        }

        with st.form("marks_form"):
            entries = {}
            cols = st.columns(2)
            for i, sub in enumerate(subjects):
                with cols[i % 2]:
                    entries[sub["id"]] = st.number_input(
                        sub["name"], min_value=0.0, max_value=100.0,
                        value=float(existing.get(sub["id"], 0.0)), step=1.0,
                        key=f"mark_{sub['id']}_{term}_{year}",
                    )
            if st.form_submit_button(f"Save Term {term} Marks for {student['name']}"):
                for subject_id, mark_val in entries.items():
                    db.save_mark(student["reg_no"], subject_id, term, year, mark_val)
                st.success(f"Term {term} marks saved for {student['name']} ({year}).")

    elif page == "📊 Performance & AI Insight":
        st.header("📊 Performance & AI Career-Readiness Insight")
        students = db.get_all_students()
        if not students:
            st.info("No students added yet.")
            return
        options = {f"{s['reg_no']} - {s['name']} ({s['stream_name']})": s for s in students}
        chosen = st.selectbox("Select Student", list(options.keys()))
        student = options[chosen]
        render_student_chart_and_ai(student)

    elif page == "⬇️ Downloadable Reports":
        st.header("⬇️ Downloadable Student Reports")
        students = db.get_all_students()
        if not students:
            st.info("No students added yet.")
            return
        options = {f"{s['reg_no']} - {s['name']} ({s['stream_name']})": s for s in students}
        chosen = st.selectbox("Select Student", list(options.keys()))
        student = options[chosen]

        tab1, tab2 = st.tabs(["📄 Single Term Report", "📑 End-of-Year Summary Report"])

        with tab1:
            col1, col2 = st.columns(2)
            term = col1.selectbox("Term", [1, 2, 3], key="report_term")
            year = col2.number_input("Year", min_value=2000, max_value=2100, value=2026, step=1, key="report_year")

            marks_rows = [
                m for m in db.get_marks_for_student(student["reg_no"], year=year) if m["term"] == term
            ]
            if not marks_rows:
                st.info("No marks recorded for this term/year yet.")
            else:
                st.dataframe(pd.DataFrame(marks_rows)[["subject_name", "marks"]],
                             use_container_width=True, hide_index=True)

                ai_plan, ai_summary = None, None
                if student.get("career_id"):
                    avg_marks = {r["subject_name"]: r["marks"] for r in marks_rows}
                    cutoffs = db.get_career_cutoffs(student["career_id"])
                    if cutoffs:
                        ai_plan = ai_advisor.build_improvement_plan(avg_marks, cutoffs)
                        ai_summary = ai_advisor.overall_summary(ai_plan)

                pdf_bytes = pdf_report.generate_term_report(
                    student, term, year, marks_rows, ai_plan, ai_summary
                )
                st.download_button(
                    "⬇️ Download Term Report (PDF)",
                    data=pdf_bytes,
                    file_name=f"{student['reg_no']}_term{term}_{year}_report.pdf",
                    mime="application/pdf",
                )

        with tab2:
            year_summary = st.number_input("Year", min_value=2000, max_value=2100, value=2026, step=1, key="summary_year")
            all_marks = [m for m in db.get_marks_for_student(student["reg_no"], year=year_summary)]
            if not all_marks:
                st.info("No marks recorded for this year yet.")
            else:
                df = pd.DataFrame(all_marks)
                pivot = df.pivot_table(index="subject_name", columns="term", values="marks", aggfunc="mean")
                pivot = pivot.reindex(columns=[1, 2, 3])
                pivot["average"] = pivot.mean(axis=1, skipna=True).round(2)
                pivot = pivot.round(2)
                st.dataframe(pivot, use_container_width=True)

                subject_term_avgs = []
                for subj, row in pivot.iterrows():
                    subject_term_avgs.append({
                        "subject_name": subj,
                        "term1": row.get(1, "-"),
                        "term2": row.get(2, "-"),
                        "term3": row.get(3, "-"),
                        "average": row["average"],
                    })
                overall_avg = round(pivot["average"].mean(), 2)
                st.metric("Overall Yearly Average", overall_avg)

                ai_plan, ai_summary = None, None
                if student.get("career_id"):
                    avg_marks = {row["subject_name"]: row["average"] for row in subject_term_avgs}
                    cutoffs = db.get_career_cutoffs(student["career_id"])
                    if cutoffs:
                        ai_plan = ai_advisor.build_improvement_plan(avg_marks, cutoffs)
                        ai_summary = ai_advisor.overall_summary(ai_plan)
                        st.info(ai_summary)

                pdf_bytes = pdf_report.generate_year_summary_report(
                    student, year_summary, subject_term_avgs, overall_avg, ai_plan, ai_summary
                )
                st.download_button(
                    "⬇️ Download End-of-Year Summary (PDF)",
                    data=pdf_bytes,
                    file_name=f"{student['reg_no']}_{year_summary}_year_summary.pdf",
                    mime="application/pdf",
                )


# ---------------------------------------------------------------------------
# MAIN ROUTER
# ---------------------------------------------------------------------------
def main():
    if not st.session_state.user:
        login_screen()
    elif st.session_state.user["role"] == "admin":
        admin_dashboard()
    else:
        teacher_dashboard()


if __name__ == "__main__":
    main()
