import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(page_title="cgpatrakr", page_icon="🎓", layout="wide")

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
        help="Your goal Cumulative GPA. Top product companies (Google, Microsoft, Amazon) typically require 7.5 to 8.5+."
    )

    st.divider()
    st.subheader("🎨 Website Theme")
    theme_mode = st.radio(
        "Color Mode",
        ["Auto (Based on CGPA Standing)", "Custom Accent Color"],
        help="Auto mode shifts the app's color palette to Green (≥8.5), Blue (7.0–8.49), or Red (<7.0 / Active Backlog)."
    )
    custom_color = "#6366F1"
    if theme_mode == "Custom Accent Color":
        custom_color = st.color_picker("Pick Accent Color", "#6366F1")

# --- HEADER ---
st.title("🎓 cgpatrakr")
st.caption("Credit-weighted CGPA tracker, future SGPA simulator & company eligibility checker.")

# --- SEMESTER INPUT GRID ---
st.subheader("1. Semester-by-Semester Breakdown")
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
                help="Credits represent the weightage of a semester based on lecture/lab hours. Higher-credit semesters impact your CGPA more."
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

                sgpa = st.number_input(
                    "SGPA",
                    min_value=0.0, max_value=10.0,
                    value=0.0 if is_failed else 8.2,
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

# --- CORE CREDIT-WEIGHTED CALCULATIONS ---
earned_points = 0.0
counted_credits = 0.0
remaining_credits = 0.0
has_active_backlog = False

history_labels = []
running_cgpa_history = []

for s in sem_data:
    if s["completed"]:
        if "Detained" in s["status"]:
            remaining_credits += s["credits"]
            has_active_backlog = True
        else:
            if "Failed" in s["status"]:
                has_active_backlog = True
            earned_points += s["sgpa"] * s["credits"]
            counted_credits += s["credits"]
            history_labels.append(f"Sem {s['sem']}")
            running_cgpa_history.append(round(earned_points / counted_credits, 2))
    else:
        remaining_credits += s["credits"]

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

# --- KEY METRICS BANNER ---
st.divider()
st.subheader(f"2. Analytics & Trajectory — *{standing_label}*")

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

# --- INTERACTIVE GRAPH & COMPANY CUTOFFS ---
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
        height=400,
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
