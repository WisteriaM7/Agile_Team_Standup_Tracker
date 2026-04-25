import streamlit as st
import json
from datetime import date, datetime
from agents import summary_agent, blocker_detector, sprint_progress_estimator
from storage import (
    save_update, load_sprint_updates, get_all_sprints,
    load_sprint_meta, save_sprint_meta, export_daily_digest,
    export_weekly_digest
)

st.set_page_config(page_title="Agile Standup Tracker", page_icon="🏃", layout="wide")

st.title("🏃 Agile Team Standup Tracker")
st.caption("AI-powered async standup system using Ollama")

# Sidebar - Sprint Setup & Navigation
with st.sidebar:
    st.header("⚙️ Sprint Setup")

    all_sprints = get_all_sprints()
    sprint_options = all_sprints + ["+ Create New Sprint"]
    selected = st.selectbox("Select Sprint", sprint_options)

    if selected == "+ Create New Sprint":
        new_sprint = st.text_input("Sprint Name", placeholder="e.g. Sprint-5")
        sprint_goal = st.text_area("Sprint Goal", placeholder="What does this sprint aim to achieve?")
        sprint_start = st.date_input("Start Date", value=date.today())
        sprint_end = st.date_input("End Date")
        if st.button("✅ Create Sprint", use_container_width=True, type="primary"):
            if new_sprint:
                save_sprint_meta(new_sprint, {
                    "goal": sprint_goal,
                    "start": str(sprint_start),
                    "end": str(sprint_end),
                    "created": str(datetime.now())
                })
                st.success(f"Sprint '{new_sprint}' created!")
                st.rerun()
        st.stop()
    else:
        current_sprint = selected
        meta = load_sprint_meta(current_sprint)
        if meta:
            st.write(f"**Goal:** {meta.get('goal', 'N/A')}")
            st.write(f"**Start:** {meta.get('start', 'N/A')}")
            st.write(f"**End:** {meta.get('end', 'N/A')}")

    st.divider()
    st.header("📤 Export")
    today_str = str(date.today())
    if st.button("📄 Daily Digest (Today)", use_container_width=True):
        digest = export_daily_digest(current_sprint, today_str)
        st.download_button(
            "⬇️ Download Daily Digest",
            data=digest,
            file_name=f"{current_sprint}_daily_{today_str}.txt",
            mime="text/plain"
        )
    if st.button("📊 Weekly Digest", use_container_width=True):
        digest = export_weekly_digest(current_sprint)
        st.download_button(
            "⬇️ Download Weekly Digest",
            data=digest,
            file_name=f"{current_sprint}_weekly.txt",
            mime="text/plain"
        )

# Guard: need a sprint selected
if not all_sprints:
    st.info("👈 No sprints yet. Create a sprint in the sidebar to get started!")
    st.stop()

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📝 Submit Update", "📋 Team Dashboard", "🤖 AI Analysis", "📜 Sprint Log"])

# ── TAB 1: Submit Update ──────────────────────────────────────────────────────
with tab1:
    st.subheader(f"📝 Submit Your Standup — {current_sprint}")

    with st.form("standup_form"):
        member_name = st.text_input("Your Name", placeholder="e.g. Alice")
        col1, col2 = st.columns(2)
        with col1:
            update_date = st.date_input("Date", value=date.today())
        with col2:
            status = st.selectbox("Status", ["On Track", "At Risk", "Blocked"])

        yesterday = st.text_area("✅ What did you do yesterday?", placeholder="Completed the login API, reviewed PRs...")
        today_plan = st.text_area("🎯 What will you do today?", placeholder="Working on dashboard UI, fixing bug #42...")
        blockers = st.text_area("🚧 Any blockers?", placeholder="Waiting for design assets, unclear requirements on X...")
        tasks_done = st.number_input("Tasks completed this sprint so far", min_value=0, value=0)
        tasks_total = st.number_input("Total tasks assigned this sprint", min_value=1, value=5)

        submitted = st.form_submit_button("🚀 Submit Update", use_container_width=True, type="primary")

    if submitted:
        if not member_name:
            st.error("Please enter your name!")
        else:
            entry = {
                "name": member_name,
                "date": str(update_date),
                "status": status,
                "yesterday": yesterday,
                "today": today_plan,
                "blockers": blockers,
                "tasks_done": tasks_done,
                "tasks_total": tasks_total,
                "submitted_at": str(datetime.now())
            }
            save_update(current_sprint, entry)
            st.success(f"✅ Update submitted for **{member_name}**!")
            st.balloons()

# ── TAB 2: Team Dashboard ─────────────────────────────────────────────────────
with tab2:
    st.subheader(f"📋 Team Dashboard — {current_sprint}")

    updates = load_sprint_updates(current_sprint)
    if not updates:
        st.info("No updates submitted yet for this sprint.")
    else:
        today_str = str(date.today())
        today_updates = [u for u in updates if u["date"] == today_str]
        other_updates = [u for u in updates if u["date"] != today_str]

        # Today's updates
        st.markdown(f"### Today's Updates ({len(today_updates)} members)")
        if today_updates:
            for u in today_updates:
                status_icon = {"On Track": "🟢", "At Risk": "🟡", "Blocked": "🔴"}.get(u["status"], "⚪")
                with st.expander(f"{status_icon} {u['name']} — {u['status']}"):
                    st.write(f"**Yesterday:** {u['yesterday']}")
                    st.write(f"**Today:** {u['today']}")
                    if u["blockers"]:
                        st.write(f"**Blockers:** {u['blockers']}")
                    progress = u["tasks_done"] / u["tasks_total"] if u["tasks_total"] else 0
                    st.progress(progress, text=f"Tasks: {u['tasks_done']}/{u['tasks_total']}")
        else:
            st.info("No updates submitted today yet.")

        # Team health overview
        st.divider()
        st.markdown("### 📊 Team Health Overview")
        all_statuses = [u["status"] for u in updates]
        col1, col2, col3 = st.columns(3)
        col1.metric("🟢 On Track", all_statuses.count("On Track"))
        col2.metric("🟡 At Risk", all_statuses.count("At Risk"))
        col3.metric("🔴 Blocked", all_statuses.count("Blocked"))

        total_done = sum(u["tasks_done"] for u in updates)
        total_tasks = sum(u["tasks_total"] for u in updates)
        if total_tasks:
            st.progress(total_done / total_tasks, text=f"Sprint Progress: {total_done}/{total_tasks} tasks")

# ── TAB 3: AI Analysis ───────────────────────────────────────────────────────
with tab3:
    st.subheader(f"🤖 AI Analysis — {current_sprint}")

    updates = load_sprint_updates(current_sprint)
    if not updates:
        st.info("Submit some standup updates first to run AI analysis.")
    else:
        today_str = str(date.today())
        today_updates = [u for u in updates if u["date"] == today_str]
        use_updates = today_updates if today_updates else updates

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("📝 Run Summary Agent", use_container_width=True, type="primary"):
                with st.spinner("Summarizing team updates..."):
                    result = summary_agent(use_updates, current_sprint)
                st.session_state["summary_result"] = result

        with col2:
            if st.button("🚧 Run Blocker Detector", use_container_width=True, type="primary"):
                with st.spinner("Detecting blockers..."):
                    result = blocker_detector(use_updates, current_sprint)
                st.session_state["blocker_result"] = result

        with col3:
            if st.button("📈 Run Sprint Estimator", use_container_width=True, type="primary"):
                with st.spinner("Estimating sprint progress..."):
                    meta = load_sprint_meta(current_sprint)
                    result = sprint_progress_estimator(use_updates, current_sprint, meta)
                st.session_state["progress_result"] = result

        st.divider()

        if "summary_result" in st.session_state:
            st.markdown("### 📝 Team Summary")
            st.markdown(st.session_state["summary_result"])

        if "blocker_result" in st.session_state:
            st.markdown("### 🚧 Blocker Report")
            st.markdown(st.session_state["blocker_result"])

        if "progress_result" in st.session_state:
            st.markdown("### 📈 Sprint Progress Estimate")
            st.markdown(st.session_state["progress_result"])

        st.divider()
        if st.button("🚀 Run All Agents", use_container_width=True):
            meta = load_sprint_meta(current_sprint)
            with st.spinner("Running all agents..."):
                st.session_state["summary_result"] = summary_agent(use_updates, current_sprint)
                st.session_state["blocker_result"] = blocker_detector(use_updates, current_sprint)
                st.session_state["progress_result"] = sprint_progress_estimator(use_updates, current_sprint, meta)
            st.rerun()

# ── TAB 4: Sprint Log ─────────────────────────────────────────────────────────
with tab4:
    st.subheader(f"📜 Full Sprint Log — {current_sprint}")

    updates = load_sprint_updates(current_sprint)
    if not updates:
        st.info("No updates logged yet.")
    else:
        # Group by date
        dates = sorted(set(u["date"] for u in updates), reverse=True)
        for d in dates:
            day_updates = [u for u in updates if u["date"] == d]
            st.markdown(f"#### 📅 {d} ({len(day_updates)} updates)")
            for u in day_updates:
                status_icon = {"On Track": "🟢", "At Risk": "🟡", "Blocked": "🔴"}.get(u["status"], "⚪")
                with st.expander(f"{status_icon} {u['name']}"):
                    st.write(f"**Yesterday:** {u['yesterday']}")
                    st.write(f"**Today:** {u['today']}")
                    st.write(f"**Blockers:** {u['blockers'] or 'None'}")
                    st.write(f"**Tasks:** {u['tasks_done']}/{u['tasks_total']}")
            st.divider()
