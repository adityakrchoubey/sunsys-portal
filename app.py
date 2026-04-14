import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import os

# --- 1. DATABASE ENGINE ---
def init_db():
    conn = sqlite3.connect('tasks_pro.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS work_tasks
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  task_name TEXT, assigned_to TEXT, 
                  status TEXT, priority TEXT, comments TEXT,
                  timestamp TEXT)''')
    conn.commit()
    conn.close()

init_db()

# --- 2. BRANDED UI STYLING ---
st.set_page_config(page_title="SunSys Work Portal", page_icon="☀️", layout="wide")

st.markdown("""
    <style>
    .stApp { background-color: #ffffff; color: #1C4694; }
    div[data-testid="stMetricValue"] { color: #E47F15; font-weight: bold; }
    .stButton>button { border-radius: 8px; background-color: #1C4694; color: white; font-weight: bold; }
    .stButton>button:hover { border-color: #E47F15 !important; color: #E47F15 !important; }
    </style>
    """, unsafe_allow_html=True)

# --- 3. GLOBAL LOGO ---
LOGO_FILE = "sunsys logo.jpeg"
def show_logo():
    if os.path.exists(LOGO_FILE):
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            st.image(LOGO_FILE, use_container_width=True)
    else:
        st.warning("⚠️ Logo file 'sunsys logo.jpeg' not found.")

show_logo()

# --- 4. SECURE AUTHENTICATION ---
# Unified Priority List to prevent ValueErrors
PRIORITIES = ["🔥 High", "⚡ Medium", "🧊 Low"]

CREDENTIALS = {
    "HR Manager": {"username": "admin", "password": "admin2026"},
    "Employee": {
        "Aditya": "student2026",
        "Rahul": "student2026",
        "Priya": "student2026",
        "Mona": "student2026",
    }
}

if "auth" not in st.session_state:
    st.session_state.auth = False
    st.session_state.role = None
    st.session_state.user = None

if not st.session_state.auth:
    st.markdown("<h2 style='text-align: center; color: #1C4694;'>SunSys Secure Login</h2>", unsafe_allow_html=True)
    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            role_input = st.selectbox("Role", ["Employee", "HR Manager"])
            user_input = st.text_input("Username")
        with c2:
            pwd_input = st.text_input("Password", type="password")
            st.write("##")
            if st.button("Access Portal"):
                if role_input == "HR Manager" and user_input == "admin" and pwd_input == "admin2026":
                    st.session_state.auth, st.session_state.role = True, "HR"
                    st.rerun()
                elif role_input == "Employee" and user_input in CREDENTIALS["Employee"] and pwd_input == "student2026":
                    st.session_state.auth, st.session_state.role, st.session_state.user = True, "Employee", user_input
                    st.rerun()
                else:
                    st.error("Invalid Credentials")
else:
    with st.sidebar:
        st.success(f"Logined: {st.session_state.user if st.session_state.user else 'Admin'}")
        if st.button("Logout"):
            st.session_state.auth = False
            st.rerun()

    if st.session_state.role == "HR":
        st.title("📊 HR Command Center")
        conn = sqlite3.connect('tasks_pro.db')
        df = pd.read_sql_query("SELECT * FROM work_tasks", conn)
        
        tab1, tab2, tab3 = st.tabs(["🆕 Assign Task", "📈 Team View", "⚙️ Edit/Delete"])
        
        with tab1:
            with st.form("add_task"):
                t = st.text_input("Task Description")
                e = st.selectbox("Employee", list(CREDENTIALS["Employee"].keys()))
                p = st.selectbox("Priority", PRIORITIES)
                if st.form_submit_button("Assign to Team"):
                    if t:
                        dt = datetime.now().strftime("%d %b, %H:%M")
                        cur = conn.cursor()
                        cur.execute("INSERT INTO work_tasks (task_name, assigned_to, status, priority, comments, timestamp) VALUES (?,?,?,?,?,?)", 
                                   (t, e, 'Pending', p, '', dt))
                        conn.commit()
                        st.success("Task Synchronized!")
                        st.rerun()

        with tab2:
            st.dataframe(df, use_container_width=True, hide_index=True)

        with tab3:
            for index, row in df.iterrows():
                with st.expander(f"Edit: {row['task_name']} ({row['assigned_to']})"):
                    c1, c2, c3 = st.columns(3)
                    new_task_name = c1.text_input("Task Name", value=row['task_name'], key=f"et_{row['id']}")
                    new_emp = c2.selectbox("Reassign", list(CREDENTIALS["Employee"].keys()), 
                                         index=list(CREDENTIALS["Employee"].keys()).index(row['assigned_to']), key=f"ee_{row['id']}")
                    
                    # FIXED LINE: We use the PRIORITIES list which contains emojis
                    try:
                        p_index = PRIORITIES.index(row['priority'])
                    except ValueError:
                        p_index = 0 # Default to High if something is wrong
                        
                    new_pri = c3.selectbox("Priority", PRIORITIES, index=p_index, key=f"ep_{row['id']}")
                    
                    bc1, bc2 = st.columns(2)
                    if bc1.button("💾 Save", key=f"s_{row['id']}"):
                        cur = conn.cursor()
                        cur.execute("UPDATE work_tasks SET task_name=?, assigned_to=?, priority=? WHERE id=?", 
                                   (new_task_name, new_emp, new_pri, row['id']))
                        conn.commit()
                        st.rerun()
                    if bc2.button("🗑️ Delete", key=f"d_{row['id']}"):
                        cur = conn.cursor()
                        cur.execute("DELETE FROM work_tasks WHERE id=?", (row['id'],))
                        conn.commit()
                        st.rerun()
        conn.close()

    else:
        # Employee View
        st.title(f"🚀 {st.session_state.user}'s Worklist")
        conn = sqlite3.connect('tasks_pro.db')
        tasks = pd.read_sql_query(f"SELECT * FROM work_tasks WHERE assigned_to = '{st.session_state.user}'", conn)
        for _, row in tasks.iterrows():
            with st.container(border=True):
                st.subheader(row['task_name'])
                st.caption(f"Priority: {row['priority']} | Assigned: {row['timestamp']}")
                c1, c2 = st.columns(2)
                new_s = c1.select_slider("Status", ["Pending", "In Progress", "Completed"], value=row['status'], key=f"sw{row['id']}")
                new_c = c2.text_input("Remarks", value=row['comments'], key=f"cw{row['id']}")
                if st.button("Update HR", key=f"bw{row['id']}"):
                    cur = conn.cursor()
                    cur.execute("UPDATE work_tasks SET status=?, comments=? WHERE id=?", (new_s, new_c, row['id']))
                    conn.commit()
                    st.rerun()
        conn.close()