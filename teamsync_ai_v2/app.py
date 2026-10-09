
import sqlite3
from pathlib import Path

import streamlit as st
import pandas as pd
import database as db


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="TeamSync AI | Company Workspace",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# GALACTIC CSS THEME
# ==========================================

css_path = Path(__file__).resolve().parent / "style.css"

if css_path.is_file():
    try:
        css_content = css_path.read_text(encoding="utf-8")
        st.markdown(
            f"<style>{css_content}</style>",
            unsafe_allow_html=True
        )
    except OSError as error:
        st.warning(f"Unable to load Galactic theme: {error}")
else:
    st.warning(
        "style.css not found. Default theme enabled. "
        "Place style.css in the same folder as app.py."
    )


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

db.init()


# ==========================================
# APPLICATION HEADER
# ==========================================

st.title("🌌 TeamSync AI")
st.caption(
    "Galactic Command Center | Company Workspaces | "
    "Employee Collaboration"
)

st.info(
    "Prototype only: do not enter real employee data. "
    "Personality preferences must not be used for hiring, "
    "promotion, pay, or disciplinary decisions."
)


# ==========================================
# INPUT VALIDATION
# ==========================================

def valid(name, email, password):
    if (
        not name.strip()
        or "@" not in email
        or len(password) < 12
    ):
        st.error(
            "Provide a name, valid email, and a password "
            "of at least 12 characters."
        )
        return False

    return True


# ==========================================
# SESSION MANAGEMENT
# ==========================================

if "user" not in st.session_state:
    st.session_state.user = None


# ==========================================
# AUTHENTICATION
# ==========================================

if st.session_state.user is None:

    st.subheader("🚀 Enter the Galactic Workspace")

    login, create, accept = st.tabs(
        [
            "🔐 Sign In",
            "🏢 Register Company",
            "✉️ Accept Invitation"
        ]
    )

    # --------------------------------------
    # SIGN IN
    # --------------------------------------

    with login:

        st.subheader("Access Your Command Center")

        available = db.companies()

        if available:

            with st.form("login"):

                company = st.selectbox(
                    "Company",
                    available,
                    format_func=lambda c: (
                        c["name"] + " (#" + str(c["id"]) + ")"
                    )
                )

                email = st.text_input("Email")

                password = st.text_input(
                    "Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "🚀 Sign In",
                    use_container_width=True
                )

            if submitted:

                user = db.authenticate(
                    company["id"],
                    email,
                    password
                )

                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Invalid credentials.")

        else:
            st.info(
                "No companies registered yet. "
                "Create a company first."
            )

    # --------------------------------------
    # REGISTER COMPANY
    # --------------------------------------

    with create:

        st.subheader("🏢 Establish a Company Workspace")

        with st.form("create"):

            company_name = st.text_input("Company Name")

            admin_name = st.text_input(
                "Administrator Name"
            )

            admin_email = st.text_input(
                "Administrator Email"
            )

            admin_password = st.text_input(
                "Administrator Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "✨ Create Company",
                use_container_width=True
            )

        if submitted:

            if not company_name.strip():
                st.error("Please enter a company name.")

            elif valid(
                admin_name,
                admin_email,
                admin_password
            ):

                try:
                    db.register_company(
                        company_name,
                        admin_name,
                        admin_email,
                        admin_password
                    )

                    st.success(
                        "Company created successfully! "
                        "Sign in using the first tab."
                    )

                except sqlite3.IntegrityError:
                    st.error(
                        "Could not create company."
                    )

    # --------------------------------------
    # ACCEPT INVITATION
    # --------------------------------------

    with accept:

        st.subheader("✉️ Join Your Company")

        with st.form("accept"):

            code = st.text_input(
                "Invitation Code"
            )

            name = st.text_input(
                "Your Name"
            )

            email = st.text_input(
                "Your Email"
            )

            password = st.text_input(
                "Create Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "🌠 Join Company",
                use_container_width=True
            )

        if submitted and valid(
            name,
            email,
            password
        ):

            try:
                db.redeem(
                    code,
                    name,
                    email,
                    password
                )

                st.success(
                    "Account created successfully! "
                    "Sign in using the first tab."
                )

            except (ValueError, sqlite3.IntegrityError) as exc:

                if isinstance(exc, ValueError):
                    st.error(str(exc))
                else:
                    st.error(
                        "Email already registered "
                        "in this company."
                    )

    st.stop()


# ==========================================
# AUTHENTICATED USER
# ==========================================

user = st.session_state.user


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

with st.sidebar:

    st.title("🌌 TeamSync AI")

    st.divider()

    st.markdown(f"### 👤 {user['name']}")

    st.caption(
        f"Role: {user['role'].title()}"
    )

    st.caption(
        f"Company #{user['company_id']}"
    )

    st.divider()

    st.markdown("### 🚀 Galactic Navigation")

    if user["role"] == "admin":
        st.write("🏢 Administration")
        st.write("👥 Company Members")
        st.write("✉️ Invitations")

    elif user["role"] == "manager":
        st.write("👥 Team Overview")
        st.write("💬 Work Preferences")

    else:
        st.write("👤 My Workspace")
        st.write("⚙️ My Preferences")

    st.divider()

    if st.button(
        "🚪 Sign Out",
        use_container_width=True
    ):
        st.session_state.user = None
        st.rerun()


# ==========================================
# WORKSPACE HEADER
# ==========================================

st.header("🚀 Galactic Command Center")

st.subheader(
    f"Welcome, {user['name']}!"
)

st.caption(
    f"Workspace access: {user['role'].title()}"
)

st.divider()


# ==========================================
# ADMINISTRATOR DASHBOARD
# ==========================================

if user["role"] == "admin":

    st.subheader("🏢 Company Administration")

    st.write(
        "Manage invitations and company members. "
        "Company data is scoped to your workspace."
    )

    members = db.users_for_company(
        user["company_id"]
    )

    total_members = len(members)

    total_managers = sum(
        1 for member in members
        if member["role"] == "manager"
    )

    total_employees = sum(
        1 for member in members
        if member["role"] == "employee"
    )

    # Dashboard metrics

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "👥 Total Members",
            total_members
        )

    with col2:
        st.metric(
            "🛡️ Managers",
            total_managers
        )

    with col3:
        st.metric(
            "🚀 Employees",
            total_employees
        )

    st.divider()

    # Company member directory

    st.subheader("👥 Company Member Directory")

    member_df = pd.DataFrame(members)

    if not member_df.empty:

        member_df = member_df.drop(
            columns=["manager_id"],
            errors="ignore"
        )

        st.dataframe(
            member_df,
            hide_index=True,
            use_container_width=True
        )

    else:
        st.info("No members found.")

    st.divider()

    # Invitation management

    st.subheader("✉️ Generate Invitations")

    with st.form("invite"):

        role = st.selectbox(
            "Invite Role",
            ["employee", "manager"]
        )

        managers = [
            member for member in members
            if member["role"] == "manager"
        ]

        manager = None

        if role == "employee":

            manager = st.selectbox(
                "Assign Employee to Manager (Optional)",
                [None] + managers,
                format_func=lambda m: (
                    "Unassigned"
                    if m is None
                    else m["name"]
                )
            )

        submitted = st.form_submit_button(
            "✨ Generate Invitation",
            use_container_width=True
        )

    if submitted:

        token = db.create_invite(
            user["company_id"],
            role,
            manager["id"] if manager else None
        )

        st.success(
            "Invitation generated successfully."
        )

        st.code(token)

        st.warning(
            "Copy and share this invitation securely. "
            "It expires in 48 hours and can be used once. "
            "Do not post it publicly."
        )

    st.divider()

    st.caption(
        "Performance dashboards will use job-relevant, "
        "separately collected metrics in a later version."
    )


# ==========================================
# MANAGER DASHBOARD
# ==========================================

elif user["role"] == "manager":

    st.subheader("👥 Team Command Center")

    members = db.users_for_company(
        user["company_id"]
    )

    team = [
        member for member in members
        if member["manager_id"] == user["id"]
    ]

    st.metric(
        "🚀 Assigned Team Members",
        len(team)
    )

    st.divider()

    st.subheader("👥 Assigned Employees")

    if team:

        team_df = pd.DataFrame(team)

        st.dataframe(
            team_df[["name", "email"]],
            hide_index=True,
            use_container_width=True
        )

    else:

        st.info(
            "No employees are currently assigned to you."
        )

    st.divider()

    st.subheader(
        "💬 Voluntarily Shared Work Preferences"
    )

    shared = db.visible_team(
        user["company_id"],
        user["id"]
    )

    if shared:

        st.dataframe(
            pd.DataFrame(shared),
            hide_index=True,
            use_container_width=True
        )

    else:

        st.dataframe(
            pd.DataFrame(
                columns=[
                    "name",
                    "communication",
                    "support"
                ]
            ),
            hide_index=True,
            use_container_width=True
        )

    st.caption(
        "Unshared preferences are not visible to managers."
    )


# ==========================================
# EMPLOYEE DASHBOARD
# ==========================================

else:

    st.subheader("👤 Personal Workspace")

    st.write(
        "Record your work preferences. "
        "These are not personality diagnoses "
        "or performance scores."
    )

    p = db.get_preferences(
        user["id"]
    )

    communication_options = [
        "",
        "Written updates",
        "Short meetings",
        "One-to-one conversations",
        "Group discussions"
    ]

    saved_communication = p["communication"]

    selected_index = (
        communication_options.index(saved_communication)
        if saved_communication in communication_options
        else 0
    )

    with st.form("preferences"):

        communication = st.selectbox(
            "Preferred Communication",
            communication_options,
            index=selected_index
        )

        support = st.text_area(
            "What Helps You Collaborate?",
            value=p["support"]
        )

        share = st.checkbox(
            "Allow my assigned manager to see these preferences",
            value=bool(p["share_with_manager"])
        )

        submitted = st.form_submit_button(
            "💾 Save Preferences",
            use_container_width=True
        )

    if submitted:

        db.save_preferences(
            user["id"],
            communication,
            support,
            share
        )

        st.success(
            "Preferences saved successfully."
        )

    st.caption(
        "You can turn sharing off at any time."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "🌌 TeamSync AI | Galactic Command Center"
)

st.caption(
    "Local development prototype: for production, "
    "add email verification, HTTPS, server-side sessions, "
    "rate limits, audit logs, password reset, "
    "and a formal privacy/security review."
)
