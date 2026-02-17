import streamlit as st
import sqlite3
import pandas as pd

# -------------------------------
# DATABASE CONNECTION
# -------------------------------
conn = sqlite3.connect("event.db", check_same_thread=False)
cursor = conn.cursor()

# -------------------------------
# CREATE TABLES
# -------------------------------

# Users Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    username TEXT PRIMARY KEY,
    password TEXT,
    role TEXT
)
""")

# Events Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS events(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_name TEXT,
    event_date TEXT,
    description TEXT
)
""")

# Participants Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS participants(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_name TEXT,
    name TEXT,
    email TEXT,
    department TEXT
)
""")

conn.commit()

# -------------------------------
# SESSION STATE
# -------------------------------
if "logged" not in st.session_state:
    st.session_state.logged = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "role" not in st.session_state:
    st.session_state.role = ""

if "page" not in st.session_state:
    st.session_state.page = "login"

# -------------------------------
# REGISTER PAGE
# -------------------------------
def register_page():
    st.title("📝 Register")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    role = st.selectbox("Select Role", ["Student", "Admin"])

    if st.button("Register"):
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        if cursor.fetchone():
            st.error("Username already exists ❌")
        else:
            cursor.execute(
                "INSERT INTO users VALUES (?, ?, ?)",
                (username, password, role)
            )
            conn.commit()
            st.success("Registration Successful ✅")
            st.session_state.page = "login"
            st.rerun()

    if st.button("Go to Login"):
        st.session_state.page = "login"
        st.rerun()

# -------------------------------
# LOGIN PAGE
# -------------------------------
def login_page():
    st.title("🔐 Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )
        user = cursor.fetchone()

        if user:
            st.session_state.logged = True
            st.session_state.username = user[0]
            st.session_state.role = user[2]
            st.success("Login Successful ✅")
            st.rerun()
        else:
            st.error("Invalid Credentials ❌")

    if st.button("Go to Register"):
        st.session_state.page = "register"
        st.rerun()

# -------------------------------
# MAIN DASHBOARD
# -------------------------------
def main_app():

    st.title("🎓 College Event Management System")
    st.success(f"Welcome {st.session_state.username} ({st.session_state.role})")

    # Role-based menu
    if st.session_state.role == "Admin":
        menu = st.sidebar.selectbox(
            "Select Option",
            ["Admin Panel", "View Participants", "Dashboard", "Logout"]
        )
    else:
        menu = st.sidebar.selectbox(
            "Select Option",
            ["Student Registration", "Logout"]
        )

    # -------------------------------
    # ADMIN PANEL
    # -------------------------------
    if menu == "Admin Panel":
        st.header("🛠 Create Event")

        event_name = st.text_input("Event Name")
        event_date = st.date_input("Event Date")
        description = st.text_area("Description")

        if st.button("Create Event"):
            if event_name:
                cursor.execute(
                    "INSERT INTO events (event_name, event_date, description) VALUES (?, ?, ?)",
                    (event_name, str(event_date), description)
                )
                conn.commit()
                st.success("Event Created Successfully ✅")
            else:
                st.error("Enter Event Name")

        events_df = pd.read_sql_query("SELECT * FROM events", conn)
        st.dataframe(events_df)

    # -------------------------------
    # STUDENT REGISTRATION
    # -------------------------------
    elif menu == "Student Registration":
        st.header("📝 Event Registration")

        events_df = pd.read_sql_query("SELECT event_name FROM events", conn)

        if not events_df.empty:
            selected_event = st.selectbox("Select Event", events_df["event_name"])

            name = st.text_input("Name")
            email = st.text_input("Email")
            department = st.text_input("Department")

            if st.button("Register"):
                if name and email:
                    cursor.execute(
                        "INSERT INTO participants (event_name, name, email, department) VALUES (?, ?, ?, ?)",
                        (selected_event, name, email, department)
                    )
                    conn.commit()
                    st.success("Registered Successfully ✅")
                else:
                    st.error("Fill required fields")
        else:
            st.warning("No events available")

    # -------------------------------
    # VIEW PARTICIPANTS
    # -------------------------------
    elif menu == "View Participants":
        st.header("📊 Participants")

        participants_df = pd.read_sql_query("SELECT * FROM participants", conn)

        if not participants_df.empty:
            st.dataframe(participants_df)

            csv = participants_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download CSV",
                data=csv,
                file_name="participants.csv",
                mime="text/csv"
            )
        else:
            st.info("No participants yet")

    # -------------------------------
    # DASHBOARD
    # -------------------------------
    elif menu == "Dashboard":
        st.header("📈 Dashboard")

        total_events = cursor.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        total_participants = cursor.execute("SELECT COUNT(*) FROM participants").fetchone()[0]

        col1, col2 = st.columns(2)
        col1.metric("Total Events", total_events)
        col2.metric("Total Participants", total_participants)

        stats_df = pd.read_sql_query("""
            SELECT event_name, COUNT(*) as total
            FROM participants
            GROUP BY event_name
        """, conn)

        if not stats_df.empty:
            st.bar_chart(stats_df.set_index("event_name"))
        else:
            st.info("No data available")

    # -------------------------------
    # LOGOUT
    # -------------------------------
    elif menu == "Logout":
        st.session_state.logged = False
        st.session_state.username = ""
        st.session_state.role = ""
        st.session_state.page = "login"
        st.rerun()

# -------------------------------
# PAGE CONTROL
# -------------------------------
if st.session_state.logged:
    main_app()
else:
    if st.session_state.page == "login":
        login_page()
    else:
        register_page()
