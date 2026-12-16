import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(page_title="cgpatrakr", page_icon="🎓", layout="wide")

# --- SESSION STATE FOR SUBJECT CALCULATOR & SYNCED SGPAS ---
if "subjects" not in st.session_state:
    st.session_state.subjects = [
        {"subject": "Subject 1", "credits": 4.0, "marks": 88.0},
        {"subject": "Subject 2", "credits": 4.0, "marks": 82.0},
        {"subject": "Subject 3", "credits": 3.0, "marks": 76.0},
        {"subject": "Lab / Practical", "credits": 2.0, "marks": 91.0},
    ]

if "synced_sgpa" not in st.session_state:
    st.session_state.synced_sgpa = {}

# --- SIDEBAR: THEME & TARGET CONTROLS ---
with st.sidebar:
    st.header("⚙️ cgpatrakr Settings")

    total_sems = st.number_input(
        "Total Semesters in Degree",
        min_value=4, max_value=10, value=8, step=1,
        help="Standard B.Tech/B.E. degrees have 8 semesters."
    )

    completed_sems = st.number_input(
        "Completed Semesters",
        min_value=1, max_value=total_sems, value=2, step=1,
        help="Number of semesters whose results have been declared."
    )

    target_cgpa = st.number_input(
        "Target CGPA",
        min_value=0.0, max_value=10.0, value=8.5, step=0.05,
        help="Your goal Cumulative GPA. Top product companies typically require 7.5 to 8.5+."
    )

    st.divider()
    st.subheader("🎨 Website Theme")
    theme_mode = st.radio(
        "Color Mode",
        ["Auto (Based on CGPA Standing)", "Custom Accent Color"],
        help="Auto mode shifts the app's color palette based on your standing and active backlogs."
    )
    custom_color = "#6366F1"
    if theme_mode == "Custom Accent Color":
        custom_color = st.color_picker("Pick Accent Color", "#6366F1")

# --- HEADER ---
st.title("🎓 cgpatrakr")
st.caption("Credit-weighted CGPA tracker, trajectory charts, and subject-wise SGPA/CGPA calculator.")

# --- THREE HORIZONTAL TABS ---
tab_semesters, tab_charts, tab_calculator = st.tabs([
    "📋 Semesters Input",
    "📈 Graphs & Charts",
    "🧮 Subject CGPA Calculator"
])

# =====================================================================
# TAB 1: SEMESTERS INPUT
# =====================================================================
with tab_semesters:
    st.subheader("Semester-by-Semester Breakdown")
    sem_data = []
    cols = st.columns(4)

    for i in range(1, total_sems + 1):
        with cols[(i - 1) % 4]:
            with st.container(border=True):
                st.markdown(f"**Semester {i}**")

                credits = st.number_input(
                    "Credits",
                    min_value=1.0, max_value=40.0, value=20.0, step=0.5,
                    key=f"cred_{i}",
                    help="Credits measure subject/semester weightage based on lecture/lab hours. Higher credits shift your CGPA more."
                )

                if i <= completed_sems:
                    status = st.selectbox(
                        "Status",
                        [
                            "Cleared (Regular)",
                            "Failed / Absent (Ab/F - 0 pts)",
                            "Detained / Dropped (Excluded)"
                        ],
                        key=f"stat_{i}",
                        help="• Cleared: Standard pass.\n• Failed/Absent: Counts 0 grade points against these credits until cleared.\n• Detained/Dropped: Excluded from current CGPA denominator until repeated."
                    )

                    is_detained = "Detained" in status
                    is_failed = "Failed" in status
                    default_sgpa = st.session_state.synced_sgpa.get(i, 0.0 if is_failed else 8.2)

                    sgpa = st.number_input(
                        "SGPA",
                        min_value=0.0, max_value=10.0,
                        value=0.0 if is_detained else float(default_sgpa),
                        step=0.05,
                        key=f"sgpa_{i}",
                        disabled=is_detained,
                        help="Semester Grade Point Average (0–10 scale) for this single term."
                    )

                    sem_data.append({
                        "sem": i,
                        "credits": credits,
                        "sgpa": 0.0 if is_detained else sgpa,
                        "status": status,
                        "completed": True
                    })
                else:
                    st.info("Upcoming Semester")
                    sem_data.append({
                        "sem": i,
                        "credits": credits,
                        "sgpa": None,
                        "status": "Upcoming",
                        "completed": False
                    })

# --- CORE CREDIT-WEIGHTED CALCULATIONS (SHARED ACROSS TABS) ---
earned_points = 0.0
counted_credits = 0.0
remaining_credits = 0.0
has_active_backlog = False

history_labels = []
running_cgpa_history = []
sem_sgpa_summary = []

for s in sem_data:
    if s["completed"]:
        if "Detained" in s["status"]:
            remaining_credits += s["credits"]
            has_active_backlog = True
            sem_sgpa_summary.append({"Semester": f"Sem {s['sem']}", "Credits": s["credits"], "SGPA": "Excluded (DR)", "Status": s["status"]})
        else:
            if "Failed" in s["status"]:
                has_active_backlog = True
            earned_points += s["sgpa"] * s["credits"]
            counted_credits += s["credits"]
            history_labels.append(f"Sem {s['sem']}")
            running_cgpa_history.append(round(earned_points / counted_credits, 2))
            sem_sgpa_summary.append({"Semester": f"Sem {s['sem']}", "Credits": s["credits"], "SGPA": f"{s['sgpa']:.2f}", "Status": s["status"]})
    else:
        remaining_credits += s["credits"]
        sem_sgpa_summary.append({"Semester": f"Sem {s['sem']}", "Credits": s["credits"], "SGPA": "—", "Status": "Upcoming"})

current_cgpa = round(earned_points / counted_credits, 2) if counted_credits > 0 else 0.0
total_degree_credits = counted_credits + remaining_credits

if remaining_credits > 0:
    req_future_sgpa = round(((target_cgpa * total_degree_credits) - earned_points) / remaining_credits, 2)
    max_achievable_cgpa = round((earned_points + (10.0 * remaining_credits)) / total_degree_credits, 2)
else:
    req_future_sgpa = 0.0
    max_achievable_cgpa = current_cgpa

# --- DYNAMIC COLOR INJECTION ---
if theme_mode == "Custom Accent Color":
    accent = custom_color
    bg_tint = f"{custom_color}14"
    standing_label = "Custom Theme Active"
else:
    if has_active_backlog or current_cgpa < 7.0:
        accent = "#EF4444"
        bg_tint = "rgba(239, 68, 68, 0.07)"
        standing_label = "Action Needed (Low CGPA or Active Backlog)"
    elif current_cgpa < 8.5:
        accent = "#3B82F6"
        bg_tint = "rgba(59, 130, 246, 0.07)"
        standing_label = "Solid Standing (Product-Company Range)"
    else:
        accent = "#10B981"
        bg_tint = "rgba(16, 185, 129, 0.07)"
        standing_label = "Elite Standing (FAANG / Tier-1 Safe Zone)"

st.markdown(f"""
    <style>
    .stApp {{
        background-color: {bg_tint};
        transition: background-color 0.4s ease;
    }}
    div[data-testid="stMetricValue"] {{
        color: {accent};
    }}
    </style>
""", unsafe_allow_html=True)

# =====================================================================
# TAB 2: GRAPHS & CHARTS
# =====================================================================
with tab_charts:
    st.subheader(f"Analytics & Trajectory — *{standing_label}*")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Current CGPA",
        f"{current_cgpa:.2f}",
        delta=f"{current_cgpa - target_cgpa:+.2f} vs Target",
        help="Cumulative Grade Point Average across all counted credits so far."
    )
    m2.metric(
        "Target CGPA",
        f"{target_cgpa:.2f}",
        help="Your final graduation CGPA goal."
    )
    m3.metric(
        "Required Avg SGPA",
        f"{req_future_sgpa:.2f}" if req_future_sgpa <= 10.0 else "Impossible (>10.0)",
        delta="Achievable" if 0 <= req_future_sgpa <= 9.2 else ("Stretch Goal" if req_future_sgpa <= 10.0 else "Unreachable"),
        delta_color="normal" if req_future_sgpa <= 9.2 else "inverse",
        help="The average SGPA you need across all remaining credits to hit your Target CGPA."
    )
    m4.metric(
        "Max Possible CGPA",
        f"{max_achievable_cgpa:.2f}",
        help="The highest CGPA you can graduate with if you score a 10.0 SGPA in every remaining semester."
    )

    col_graph, col_companies = st.columns([3, 2])

    with col_graph:
        st.markdown("**CGPA Progression & Future Projection**")
        fig = go.Figure()

        if history_labels:
            fig.add_trace(go.Scatter(
                x=history_labels,
                y=running_cgpa_history,
                mode="lines+markers+text",
                text=[f"{val:.2f}" for val in running_cgpa_history],
                textposition="top center",
                name="Actual CGPA",
                line=dict(color=accent, width=4),
                marker=dict(size=9)
            ))

        if remaining_credits > 0 and history_labels:
            sim_sgpa = min(max(req_future_sgpa, 0.0), 10.0)
            proj_labels = [history_labels[-1]]
            proj_values = [current_cgpa]

            temp_pts = earned_points
            temp_creds = counted_credits

            for s in sem_data:
                if not s["completed"] or "Detained" in s["status"]:
                    temp_pts += sim_sgpa * s["credits"]
                    temp_creds += s["credits"]
                    proj_labels.append(f"Sem {s['sem']}")
                    proj_values.append(round(temp_pts / temp_creds, 2))

            trace_name = (
                f"Projected Path (at {req_future_sgpa:.2f} SGPA)"
                if req_future_sgpa <= 10.0
                else "Max Possible Path (at 10.0 SGPA)"
            )
            fig.add_trace(go.Scatter(
                x=proj_labels,
                y=proj_values,
                mode="lines+markers",
                name=trace_name,
                line=dict(color="#6B7280", width=3, dash="dash"),
                marker=dict(size=7)
            ))

        fig.add_hline(
            y=target_cgpa,
            line_dash="dot",
            line_color=accent,
            annotation_text=f"Target: {target_cgpa:.2f}",
            annotation_position="bottom right"
        )

        y_min = max(0.0, min(running_cgpa_history + [target_cgpa, 6.0]) - 0.8)
        fig.update_layout(
            yaxis_title="CGPA (0–10)",
            yaxis_range=[y_min, 10.3],
            height=380,
            margin=dict(l=20, r=20, t=30, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_companies:
        st.markdown("**Top Company Eligibility Check**")
        company_rules = [
            {"Company Tier": "Google / Microsoft / Atlassian", "Cutoff": 8.0, "Zero Backlogs": True},
            {"Company Tier": "Amazon / Uber / Goldman Sachs", "Cutoff": 7.5, "Zero Backlogs": True},
            {"Company Tier": "NVIDIA / Qualcomm / Cisco", "Cutoff": 7.5, "Zero Backlogs": True},
            {"Company Tier": "TCS Digital / Infosys SP", "Cutoff": 7.0, "Zero Backlogs": True},
            {"Company Tier": "Mass Recruiters (TCS / Wipro)", "Cutoff": 6.0, "Zero Backlogs": False},
        ]

        table_rows = []
        for c in company_rules:
            if has_active_backlog and c["Zero Backlogs"]:
                verdict = "❌ Blocked (Active Backlog)"
            elif current_cgpa >= c["Cutoff"]:
                verdict = "✅ Eligible Now"
            elif max_achievable_cgpa >= c["Cutoff"] and remaining_credits > 0:
                needed = round(((c["Cutoff"] * total_degree_credits) - earned_points) / remaining_credits, 2)
                verdict = f"⚠️ Need {needed:.2f} SGPA"
            else:
                verdict = "❌ Unreachable"

            table_rows.append({
                "Company / Tier": c["Company Tier"],
                "Min CGPA": f"{c['Cutoff']:.1f}",
                "Status": verdict
            })

        st.dataframe(pd.DataFrame(table_rows), hide_index=True, use_container_width=True)

    st.markdown("**Semester Credits & SGPA Breakdown**")
    st.dataframe(pd.DataFrame(sem_sgpa_summary), hide_index=True, use_container_width=True)

# =====================================================================
# TAB 3: SUBJECT CGPA CALCULATOR
# =====================================================================
with tab_calculator:
    st.subheader("Subject-Wise Marks to SGPA / CGPA Calculator")
    st.caption("Enter marks (out of 100) and credits for each subject to calculate your exact SGPA and simulated CGPA.")

    def marks_to_grade(marks: float):
        if marks >= 90:
            return "O", 10
        elif marks >= 80:
            return "A+", 9
        elif marks >= 70:
            return "A", 8
        elif marks >= 60:
            return "B+", 7
        elif marks >= 50:
            return "B", 6
        elif marks >= 40:
            return "C / P", 5
        else:
            return "F (Fail)", 0

    col_add, col_reset = st.columns([1, 1])
    with col_add:
        if st.button("➕ Add Subject Row"):
            idx = len(st.session_state.subjects) + 1
            st.session_state.subjects.append({"subject": f"Subject {idx}", "credits": 3.0, "marks": 80.0})
            st.rerun()
    with col_reset:
        if st.button("🗑️ Remove Last Row") and len(st.session_state.subjects) > 1:
            st.session_state.subjects.pop()
            st.rerun()

    updated_subjects = []
    for idx, subj in enumerate(st.session_state.subjects):
        c1, c2, c3, c4 = st.columns([3, 1.5, 1.5, 2])
        with c1:
            name = st.text_input("Subject Name", value=subj["subject"], key=f"subj_name_{idx}", label_visibility="collapsed" if idx > 0 else "visible")
        with c2:
            cred = st.number_input("Credits", min_value=0.5, max_value=20.0, value=float(subj["credits"]), step=0.5, key=f"subj_cred_{idx}", label_visibility="collapsed" if idx > 0 else "visible")
        with c3:
            marks = st.number_input("Marks (/100)", min_value=0.0, max_value=100.0, value=float(subj["marks"]), step=1.0, key=f"subj_marks_{idx}", label_visibility="collapsed" if idx > 0 else "visible")
        with c4:
            grade_label, gp = marks_to_grade(marks)
            st.markdown(f"**Grade:** `{grade_label}` • **GP:** `{gp}` • **Pts:** `{gp * cred:.1f}`")

        updated_subjects.append({"subject": name, "credits": cred, "marks": marks})

    st.session_state.subjects = updated_subjects

    calc_total_credits = sum(item["credits"] for item in updated_subjects)
    calc_total_points = sum(marks_to_grade(item["marks"])[1] * item["credits"] for item in updated_subjects)
    calc_sgpa = round(calc_total_points / calc_total_credits, 2) if calc_total_credits > 0 else 0.0

    # Simulated CGPA if this calculated SGPA is added as a new completed semester
    sim_new_cgpa = round(
        (earned_points + (calc_sgpa * calc_total_credits)) / (counted_credits + calc_total_credits),
        2
    ) if (counted_credits + calc_total_credits) > 0 else calc_sgpa

    st.divider()
    r1, r2, r3 = st.columns(3)
    r1.metric("Calculated Subject Credits", f"{calc_total_credits:.1f}")
    r2.metric("Calculated Semester SGPA", f"{calc_sgpa:.2f}")
    r3.metric("CGPA If Added as Next Term", f"{sim_new_cgpa:.2f}", delta=f"{sim_new_cgpa - current_cgpa:+.2f} vs Current")

    st.markdown("**Send Calculated SGPA to a Completed Semester in Tab 1**")
    sync_col1, sync_col2 = st.columns([2, 1])
    with sync_col1:
        target_sem_slot = st.selectbox(
            "Choose Semester Slot to Update",
            options=list(range(1, int(completed_sems) + 1)),
            format_func=lambda x: f"Semester {x}"
        )
    with sync_col2:
        st.write("")
        st.write("")
        if st.button("Apply SGPA to Semester"):
            st.session_state.synced_sgpa[target_sem_slot] = calc_sgpa
            st.session_state[f"sgpa_{target_sem_slot}"] = calc_sgpa
            st.success(f"Applied SGPA {calc_sgpa:.2f} to Semester {target_sem_slot}. Switch to 'Semesters Input' or 'Graphs & Charts' to see it.")
