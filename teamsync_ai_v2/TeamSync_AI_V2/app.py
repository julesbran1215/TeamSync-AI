
import sqlite3
import hashlib
import secrets
import hmac
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

# =========================================================
# TEAMSYNC AI — COMPANY COLLABORATION WORKSPACE
# =========================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "teamsync.db"
CSS_PATH = BASE_DIR / "style.css"

st.set_page_config(
    page_title="TeamSync AI | Company Workspace",
    page_icon="🤝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# CSS — PORTFOLIO-INSPIRED DESIGN
# =========================================================

if CSS_PATH.is_file():
    st.markdown(
        f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )
else:
    st.warning(
        "style.css was not found. Place it in the same folder as app.py."
    )

st.markdown(
    """
    <style>
    .hero {
        padding: 2.3rem;
        border-radius: 24px;
        background: linear-gradient(
            125deg,
            rgba(48, 95, 190, .30),
            rgba(125, 67, 195, .25)
        );
        border: 1px solid rgba(170, 190, 255, .20);
        margin-bottom: 1.5rem;
    }

    .hero h1 {
        font-size: clamp(2.1rem, 4vw, 3.5rem);
        margin-bottom: .5rem;
    }

    .hero p {
        font-size: 1.05rem;
        color: #c7d5f2;
    }

    .feature-card {
        background: rgba(24, 35, 65, .78);
        border: 1px solid rgba(170, 190, 255, .16);
        border-radius: 18px;
        padding: 1.5rem;
        min-height: 175px;
        margin-bottom: 1rem;
    }

    .feature-card h3 {
        color: #f4f7ff;
    }

    .feature-card p {
        color: #afbddb;
    }

    .section-heading {
        font-size: 1.5rem;
        font-weight: 750;
        margin: 1.5rem 0 1rem;
    }

    .small-muted {
        color: #aab8d5;
        font-size: .9rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================================================
# DATABASE
# =========================================================

def connect():
    connection = sqlite3.connect(
        DB_PATH,
        timeout=15,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database():
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS app_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_workspaces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                owner_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_id)
                    REFERENCES app_users(id)
            );

            CREATE TABLE IF NOT EXISTS app_memberships (
                workspace_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                PRIMARY KEY(workspace_id, user_id),
                FOREIGN KEY(workspace_id)
                    REFERENCES app_workspaces(id),
                FOREIGN KEY(user_id)
                    REFERENCES app_users(id)
            );

            CREATE TABLE IF NOT EXISTS app_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                workspace_id INTEGER NOT NULL,
                communication TEXT,
                collaboration TEXT,
                feedback TEXT,
                focus_style TEXT,
                notes TEXT,
                updated_at TEXT NOT NULL,
                UNIQUE(user_id, workspace_id),
                FOREIGN KEY(user_id)
                    REFERENCES app_users(id),
                FOREIGN KEY(workspace_id)
                    REFERENCES app_workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS app_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT NOT NULL DEFAULT 'To Do',
                created_at TEXT NOT NULL,
                FOREIGN KEY(workspace_id)
                    REFERENCES app_workspaces(id)
            );
            """
        )


init_database()

# =========================================================
# SECURITY / AUTHENTICATION
# =========================================================

def hash_password(password):
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000,
    )
    return salt.hex() + ":" + key.hex()


def verify_password(password, stored_hash):
    try:
        salt_hex, key_hex = stored_hash.split(":")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(key_hex)

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            600000,
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_user(name, email, password):
    email = email.strip().lower()
    name = name.strip()

    if not name or "@" not in email or len(password) < 12:
        return False, (
            "Enter a name, valid email, and password "
            "of at least 12 characters."
        )

    try:
        with connect() as conn:
            conn.execute(
                """
                INSERT INTO app_users
                (name, email, password_hash, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    name,
                    email,
                    hash_password(password),
                    datetime.now().isoformat(),
                ),
            )
        return True, "Account created successfully."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."


def authenticate(email, password):
    with connect() as conn:
        user = conn.execute(
            """
            SELECT *
            FROM app_users
            WHERE email = ?
            """,
            (email.strip().lower(),),
        ).fetchone()

    if user and verify_password(
        password,
        user["password_hash"],
    ):
        return dict(user)

    return None


# =========================================================
# WORKSPACES
# =========================================================

def create_workspace(name, description, owner_id):
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO app_workspaces
            (name, description, owner_id, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                name.strip(),
                description.strip(),
                owner_id,
                datetime.now().isoformat(),
            ),
        )

        workspace_id = cursor.lastrowid

        conn.execute(
            """
            INSERT INTO app_memberships
            (workspace_id, user_id, role)
            VALUES (?, ?, 'owner')
            """,
            (workspace_id, owner_id),
        )

    return workspace_id


def get_workspaces(user_id):
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT w.*
            FROM app_workspaces w
            JOIN app_memberships m
                ON m.workspace_id = w.id
            WHERE m.user_id = ?
            ORDER BY w.id DESC
            """,
            (user_id,),
        ).fetchall()

    return [dict(row) for row in rows]


def is_member(workspace_id, user_id):
    with connect() as conn:
        row = conn.execute(
            """
            SELECT 1
            FROM app_memberships
            WHERE workspace_id = ?
              AND user_id = ?
            """,
            (workspace_id, user_id),
        ).fetchone()

    return row is not None


def get_member_count(workspace_id):
    with connect() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM app_memberships
            WHERE workspace_id = ?
            """,
            (workspace_id,),
        ).fetchone()

    return row["total"]


# =========================================================
# COLLABORATION PREFERENCES
# =========================================================

def save_preferences(
    user_id,
    workspace_id,
    communication,
    collaboration,
    feedback,
    focus_style,
    notes,
):
    if not is_member(workspace_id, user_id):
        raise PermissionError("Workspace access denied.")

    with connect() as conn:
        conn.execute(
            """
            INSERT INTO app_preferences
            (
                user_id,
                workspace_id,
                communication,
                collaboration,
                feedback,
                focus_style,
                notes,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, workspace_id)
            DO UPDATE SET
                communication = excluded.communication,
                collaboration = excluded.collaboration,
                feedback = excluded.feedback,
                focus_style = excluded.focus_style,
                notes = excluded.notes,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                workspace_id,
                communication,
                collaboration,
                feedback,
                focus_style,
                notes,
                datetime.now().isoformat(),
            ),
        )


def get_preferences(user_id, workspace_id):
    if not is_member(workspace_id, user_id):
        return None

    with connect() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM app_preferences
            WHERE user_id = ?
              AND workspace_id = ?
            """,
            (user_id, workspace_id),
        ).fetchone()

    return dict(row) if row else None


# =========================================================
# TASKS
# =========================================================

def create_task(workspace_id, user_id, title, description):
    if not is_member(workspace_id, user_id):
        raise PermissionError("Workspace access denied.")

    with connect() as conn:
        conn.execute(
            """
            INSERT INTO app_tasks
            (workspace_id, title, description, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                workspace_id,
                title.strip(),
                description.strip(),
                datetime.now().isoformat(),
            ),
        )


def get_tasks(workspace_id, user_id):
    if not is_member(workspace_id, user_id):
        return []

    with connect() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM app_tasks
            WHERE workspace_id = ?
            ORDER BY id DESC
            """,
            (workspace_id,),
        ).fetchall()

    return [dict(row) for row in rows]


def update_task_status(task_id, workspace_id, user_id, status):
    if not is_member(workspace_id, user_id):
        raise PermissionError("Workspace access denied.")

    if status not in ("To Do", "In Progress", "Completed"):
        raise ValueError("Invalid task status.")

    with connect() as conn:
        conn.execute(
            """
            UPDATE app_tasks
            SET status = ?
            WHERE id = ?
              AND workspace_id = ?
            """,
            (status, task_id, workspace_id),
        )


# =========================================================
# SESSION
# =========================================================

if "user" not in st.session_state:
    st.session_state.user = None

if "active_workspace" not in st.session_state:
    st.session_state.active_workspace = None


def logout():
    st.session_state.user = None
    st.session_state.active_workspace = None
    st.rerun()


# =========================================================
# REUSABLE UI
# =========================================================

def hero(title, subtitle):
    st.markdown(
        f"""
        <div class="hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def feature_card(icon, title, description):
    st.markdown(
        f"""
        <div class="feature-card">
            <h3>{icon} {title}</h3>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# LOGIN / REGISTRATION
# =========================================================

def login_page():
    hero(
        "🤝 TeamSync AI",
        "Smarter teamwork. Better communication. "
        "A more connected workplace.",
    )

    st.info(
        "Prototype only. Do not enter real employee or sensitive "
        "personal information."
    )

    left, right, third = st.columns(3)

    with left:
        feature_card(
            "🏢",
            "Company Workspaces",
            "Organize collaboration in dedicated team spaces.",
        )

    with right:
        feature_card(
            "🧠",
            "Work Preferences",
            "Share voluntary communication and collaboration styles.",
        )

    with third:
        feature_card(
            "📊",
            "Team Dashboard",
            "Track shared tasks and project progress.",
        )

    login_tab, register_tab = st.tabs(
        ["🔐 Sign In", "✨ Create Account"]
    )

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email Address")
            password = st.text_input(
                "Password",
                type="password",
            )
            submitted = st.form_submit_button(
                "Sign In",
                use_container_width=True,
            )

            if submitted:
                user = authenticate(email, password)

                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Invalid email or password.")

    with register_tab:
        with st.form("register_form"):
            name = st.text_input("Full Name")
            email = st.text_input("Email", key="register_email")
            password = st.text_input(
                "Password (12+ characters)",
                type="password",
                key="register_password",
            )
            confirm = st.text_input(
                "Confirm Password",
                type="password",
            )

            submitted = st.form_submit_button(
                "Create Account",
                use_container_width=True,
            )

            if submitted:
                if password != confirm:
                    st.error("Passwords do not match.")
                else:
                    success, message = create_user(
                        name,
                        email,
                        password,
                    )

                    if success:
                        st.success(message)
                        st.info("You can now sign in.")
                    else:
                        st.error(message)


# =========================================================
# DASHBOARD
# =========================================================

def dashboard_page(user):
    hero(
        "Welcome to TeamSync AI ✨",
        "Your collaboration hub for organized, "
        "connected and productive teams.",
    )

    workspaces = get_workspaces(user["id"])

    total_tasks = 0
    completed_tasks = 0

    for workspace in workspaces:
        tasks = get_tasks(workspace["id"], user["id"])
        total_tasks += len(tasks)
        completed_tasks += sum(
            task["status"] == "Completed"
            for task in tasks
        )

    col1, col2, col3 = st.columns(3)

    col1.metric("🏢 Workspaces", len(workspaces))
    col2.metric("📋 Total Tasks", total_tasks)
    col3.metric("✅ Completed", completed_tasks)

    st.markdown(
        '<div class="section-heading">Your Workspaces</div>',
        unsafe_allow_html=True,
    )

    if not workspaces:
        st.info(
            "You haven't created a workspace yet. "
            "Create one to get started."
        )

    for workspace in workspaces:
        with st.container(border=True):
            st.subheader("🏢 " + workspace["name"])
            st.write(
                workspace["description"]
                or "Your team collaboration workspace."
            )

            st.caption(
                f"Members: {get_member_count(workspace['id'])}"
            )

            if st.button(
                "Open Workspace →",
                key=f"open_{workspace['id']}",
            ):
                st.session_state.active_workspace = workspace["id"]
                st.rerun()

    st.divider()
    st.subheader("✨ Create a New Workspace")

    with st.form("workspace_form"):
        name = st.text_input("Workspace Name")
        description = st.text_area(
            "Description",
            placeholder="What will your team work on?",
        )

        submitted = st.form_submit_button(
            "Create Workspace",
            use_container_width=True,
        )

        if submitted:
            if not name.strip():
                st.error("Please enter a workspace name.")
            else:
                workspace_id = create_workspace(
                    name,
                    description,
                    user["id"],
                )
                st.session_state.active_workspace = workspace_id
                st.rerun()


# =========================================================
# WORKSPACE PAGE
# =========================================================

def workspace_page(user, workspace):
    hero(
        "🏢 Team Workspace",
        "Collaborate, organize projects, "
        "and improve communication.",
    )

    st.title(workspace["name"])
    st.write(
        workspace["description"]
        or "A space for better collaboration."
    )

    if st.button("← Back to Dashboard"):
        st.session_state.active_workspace = None
        st.rerun()

    overview, preferences, tasks_tab, insights = st.tabs(
        [
            "🏠 Overview",
            "🧠 My Preferences",
            "📋 Tasks",
            "📊 Insights",
        ]
    )

    with overview:
        st.subheader("Workspace Overview")

        all_tasks = get_tasks(workspace["id"], user["id"])
        completed = sum(
            task["status"] == "Completed"
            for task in all_tasks
        )

        a, b, c = st.columns(3)
        a.metric(
            "Team Members",
            get_member_count(workspace["id"]),
        )
        b.metric("Total Tasks", len(all_tasks))
        c.metric("Completed Tasks", completed)

        st.info(
            "TeamSync AI supports voluntary work preferences "
            "to improve collaboration and communication."
        )

    with preferences:
        st.subheader("Your Collaboration Preferences")

        st.write(
            "Share how you prefer to communicate, "
            "collaborate, and receive feedback."
        )

        existing = get_preferences(
            user["id"],
            workspace["id"],
        ) or {}

        communication_options = [
            "Email",
            "Chat",
            "Video Call",
            "In-Person",
            "Flexible",
        ]

        collaboration_options = [
            "Independent Work",
            "Team Collaboration",
            "Combination of Both",
        ]

        feedback_options = [
            "Written Feedback",
            "One-on-One Discussion",
            "Real-Time Feedback",
            "Flexible",
        ]

        focus_options = [
            "Quiet Environment",
            "Collaborative Environment",
            "Flexible Environment",
        ]

        def default_index(options, value):
            return options.index(value) if value in options else 0

        with st.form("preferences_form"):
            communication = st.selectbox(
                "Preferred Communication",
                communication_options,
                index=default_index(
                    communication_options,
                    existing.get("communication"),
                ),
            )

            collaboration = st.selectbox(
                "Preferred Collaboration",
                collaboration_options,
                index=default_index(
                    collaboration_options,
                    existing.get("collaboration"),
                ),
            )

            feedback = st.selectbox(
                "Preferred Feedback",
                feedback_options,
                index=default_index(
                    feedback_options,
                    existing.get("feedback"),
                ),
            )

            focus_style = st.selectbox(
                "Preferred Work Environment",
                focus_options,
                index=default_index(
                    focus_options,
                    existing.get("focus_style"),
                ),
            )

            notes = st.text_area(
                "Additional Preferences (Optional)",
                value=existing.get("notes") or "",
                max_chars=500,
            )

            submitted = st.form_submit_button(
                "Save Preferences",
                use_container_width=True,
            )

            if submitted:
                save_preferences(
                    user["id"],
                    workspace["id"],
                    communication,
                    collaboration,
                    feedback,
                    focus_style,
                    notes,
                )
                st.success("Your preferences have been saved.")

        st.caption(
            "These preferences are voluntary and should "
            "not be used to make employment decisions."
        )

    with tasks_tab:
        st.subheader("Team Task Management")

        with st.form("task_form"):
            title = st.text_input("Task Title")
            description = st.text_area("Task Description")

            submitted = st.form_submit_button(
                "Add Task",
                use_container_width=True,
            )

            if submitted:
                if not title.strip():
                    st.error("Please enter a task title.")
                else:
                    create_task(
                        workspace["id"],
                        user["id"],
                        title,
                        description,
                    )
                    st.rerun()

        all_tasks = get_tasks(workspace["id"], user["id"])

        if not all_tasks:
            st.info("No tasks yet. Add your first task.")

        for task in all_tasks:
            with st.container(border=True):
                st.markdown(f"**Task #{task['id']}**")
                st.write(task["title"])
                st.write(task["description"] or "")

                statuses = [
                    "To Do",
                    "In Progress",
                    "Completed",
                ]

                status = st.selectbox(
                    "Status",
                    statuses,
                    index=statuses.index(task["status"]),
                    key=f"status_{task['id']}",
                )

                if status != task["status"]:
                    update_task_status(
                        task["id"],
                        workspace["id"],
                        user["id"],
                        status,
                    )
                    st.rerun()

    with insights:
        st.subheader("Workspace Progress")

        all_tasks = get_tasks(workspace["id"], user["id"])

        status_counts = {
            "To Do": 0,
            "In Progress": 0,
            "Completed": 0,
        }

        for task in all_tasks:
            status_counts[task["status"]] += 1

        if all_tasks:
            chart_data = pd.DataFrame(
                {
                    "Status": list(status_counts.keys()),
                    "Tasks": list(status_counts.values()),
                }
            )

            st.bar_chart(
                chart_data,
                x="Status",
                y="Tasks",
            )

            progress = (
                status_counts["Completed"] / len(all_tasks)
            )

            st.progress(
                progress,
                text=f"{progress:.0%} of tasks completed",
            )
        else:
            st.info(
                "Add tasks to begin viewing progress insights."
            )

        st.caption(
            "Insights summarize task progress only. "
            "They do not score employee personalities "
            "or individual performance."
        )


# =========================================================
# MAIN APPLICATION
# =========================================================

def main():
    user = st.session_state.user

    if user is None:
        login_page()
        return

    with st.sidebar:
        st.title("🤝 TeamSync AI")
        st.caption("Company Collaboration Platform")

        st.divider()

        st.write(f"👤 **{user['name']}**")
        st.caption(user["email"])

        st.divider()

        if st.button(
            "🏠 Dashboard",
            use_container_width=True,
        ):
            st.session_state.active_workspace = None
            st.rerun()

        st.subheader("Workspaces")

        workspaces = get_workspaces(user["id"])

        for workspace in workspaces:
            if st.button(
                "🏢 " + workspace["name"],
                key=f"sidebar_{workspace['id']}",
                use_container_width=True,
            ):
                st.session_state.active_workspace = workspace["id"]
                st.rerun()

        st.divider()

        if st.button(
            "🚪 Sign Out",
            use_container_width=True,
        ):
            logout()

        st.caption("TeamSync AI • Prototype v2.0")

    active_id = st.session_state.active_workspace

    if active_id is None:
        dashboard_page(user)
        return

    selected_workspace = next(
        (
            workspace
            for workspace in workspaces
            if workspace["id"] == active_id
        ),
        None,
    )

    if selected_workspace is None:
        st.session_state.active_workspace = None
        st.warning("Workspace unavailable.")
        st.rerun()

    workspace_page(user, selected_workspace)


if __name__ == "__main__":
    main()
