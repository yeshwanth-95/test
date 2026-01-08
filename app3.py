import streamlit as st
import pandas as pd
import plotly.express as px

# -----------------------------------------------------------------------------
# 1. Page Configuration & Setup
# -----------------------------------------------------------------------------
st.set_page_config(page_title="eVidyaloka Executive Dashboard", layout="wide", page_icon="🎓")

# Session State for Navigation
if 'current_view' not in st.session_state:
    st.session_state['current_view'] = 'Home'


def set_view(view_name):
    st.session_state['current_view'] = view_name
    st.rerun()


# Helper: Load Data
@st.cache_data
def load_data():
    file_path = 'Test7.csv'  # Ensure this matches your filename
    try:
        df = pd.read_csv(file_path)
        # Ensure Grade is treated as categorical/string for better sorting/display
        df['Grade'] = df['Grade'].astype(str)
        return df
    except FileNotFoundError:
        return None


df = load_data()

if df is None:
    st.sidebar.warning("File 'Test7.csv' not found.")
    uploaded_file = st.sidebar.file_uploader("Upload CSV", type=["csv"])
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        df['Grade'] = df['Grade'].astype(str)
    else:
        st.stop()


# Helper: KPI Calculation
def calculate_kpis(data):
    if data.empty: return 0, 0
    # Defining Risk (<35% i.e. <3.5 marks) and Target (>70% i.e. >7 marks)
    # Adjust thresholds as per eVidyaloka standards
    at_risk = len(data[data['Obtained Marks'] <= 3.5])
    on_target = len(data[data['Obtained Marks'] >= 7])
    total = len(data)

    risk_pct = (at_risk / total) * 100
    target_pct = (on_target / total) * 100
    return risk_pct, target_pct


# -----------------------------------------------------------------------------
# 2. Sidebar Navigation
# -----------------------------------------------------------------------------
st.sidebar.title("Navigation")

if st.session_state['current_view'] == 'Home':
    st.sidebar.success("🏠 **Executive Summary**")
else:
    if st.sidebar.button("🏠 Executive Summary"):
        set_view('Home')

if st.session_state['current_view'] == 'Geographic':
    st.sidebar.success("📍 **Geographic & Ranking**")
else:
    if st.sidebar.button("📍 Geographic & Ranking"):
        set_view('Geographic')

if st.session_state['current_view'] == 'DeepDive':
    st.sidebar.success("🔍 **Deep Dive (Box/Heat)**")
else:
    if st.sidebar.button("🔍 Deep Dive (Box/Heat)"):
        set_view('DeepDive')

st.sidebar.divider()
st.sidebar.info(f"Total Records: {len(df):,}")

# -----------------------------------------------------------------------------
# 3. VIEW: EXECUTIVE SUMMARY
# -----------------------------------------------------------------------------
if st.session_state['current_view'] == 'Home':
    st.title("🎓 Executive Summary")

    # --- 1. State Filter ---
    st.markdown("### 1. Global Filters")
    all_states = sorted(df['State'].unique())
    selected_states = st.multiselect("Filter by State:", options=all_states, default=all_states)

    # Filter Data
    if selected_states:
        summary_df = df[df['State'].isin(selected_states)]
    else:
        summary_df = df
        st.warning("Showing all data (No state selected)")

    st.divider()

    # --- 2. Summary Table ---
    st.markdown("### 2. Performance Matrix (Grade & Subject)")

    # Group By Grade and Subject
    # Aggregations: Count, Mean, Std Dev
    agg_df = summary_df.groupby(['Grade', 'Subject'])['Obtained Marks'].agg(
        ['count', 'mean', 'std']
    ).reset_index()

    # Rename columns to match user request
    agg_df.columns = ['Grade', 'Subject', '# Students', 'Avg Score', 'Std Devi']

    # Rounding
    agg_df['Avg Score'] = agg_df['Avg Score'].round(2)
    agg_df['Std Devi'] = agg_df['Std Devi'].round(2)

    # Sort for better readability
    agg_df = agg_df.sort_values(by=['Grade', 'Subject'])

    # Display using Streamlit's dataframe (interactive sorting)
    st.dataframe(
        agg_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Grade": st.column_config.TextColumn("Grade"),
            "Avg Score": st.column_config.ProgressColumn("Avg Score", min_value=0, max_value=10, format="%.2f"),
            "Std Devi": st.column_config.NumberColumn("Std Devi", format="%.2f")
        }
    )

    st.caption("Tip: Click column headers to sort.")

# -----------------------------------------------------------------------------
# 4. VIEW: GEOGRAPHIC & RANKING
# -----------------------------------------------------------------------------
elif st.session_state['current_view'] == 'Geographic':
    st.title("📍 Geographic Performance")

    # --- Filters ---
    c1, c2 = st.columns(2)
    with c1:
        sel_grade_geo = st.multiselect("Select Grade", sorted(df['Grade'].unique()),
                                       default=sorted(df['Grade'].unique()))
    with c2:
        sel_sub_geo = st.multiselect("Select Subject", sorted(df['Subject'].unique()),
                                     default=sorted(df['Subject'].unique()))

    # Apply Filters
    geo_df = df[df['Grade'].isin(sel_grade_geo) & df['Subject'].isin(sel_sub_geo)]

    st.divider()

    # --- Dynamic Info Bar (KPIs) ---
    if not geo_df.empty:
        risk_pct, target_pct = calculate_kpis(geo_df)

        kpi1, kpi2, kpi3 = st.columns(3)
        kpi1.metric("Students Selected", f"{len(geo_df):,}")
        kpi2.metric("⚠️ At Risk (<=3.5)", f"{risk_pct:.1f}%", delta="-High Risk", delta_color="inverse")
        kpi3.metric("✅ On Target (>=7)", f"{target_pct:.1f}%", delta="Target Met")

    st.divider()

    if not geo_df.empty:
        # --- Chart 1: State Ranking ---
        st.subheader("State Ranking")
        state_rank = geo_df.groupby('State')['Obtained Marks'].mean().reset_index().sort_values(by='Obtained Marks',
                                                                                                ascending=False)

        fig1 = px.bar(state_rank, x='State', y='Obtained Marks', color='Obtained Marks',
                      title="Average Marks by State (Filtered)", text_auto='.2f', color_continuous_scale='Blues')
        st.plotly_chart(fig1, use_container_width=True)

        # --- Chart 2: Centre Drill Down ---
        st.subheader("Centre Drill Down")
        # Let user pick one state from the filtered list to drill down
        avail_states = state_rank['State'].unique()
        drill_state = st.selectbox("Select State to View Centres:", avail_states)

        centre_rank = geo_df[geo_df['State'] == drill_state].groupby('Centre Name')[
            'Obtained Marks'].mean().reset_index().sort_values(by='Obtained Marks', ascending=False)

        # Show Top 20 for readability
        top_n = 20
        if len(centre_rank) > top_n:
            st.caption(f"Showing Top {top_n} Centres out of {len(centre_rank)}")
            centre_rank = centre_rank.head(top_n)

        fig2 = px.bar(centre_rank, x='Centre Name', y='Obtained Marks', color='Obtained Marks',
                      title=f"Centre Performance in {drill_state}", color_continuous_scale='Greens')
        st.plotly_chart(fig2, use_container_width=True)

    else:
        st.info("No data matches the selected filters.")

# -----------------------------------------------------------------------------
# 5. VIEW: DEEP DIVE (BOX & HEATMAP)
# -----------------------------------------------------------------------------
elif st.session_state['current_view'] == 'DeepDive':
    st.title("🔍 Deep Dive Analysis")

    tab_box, tab_heat = st.tabs(["📊 Distribution (Box Plot)", "🔥 Heatmap"])

    # --- TAB 1: BOX PLOT ---
    with tab_box:
        st.subheader("Score Consistency Analysis")
        st.markdown("Filter by **Subject** and **Grade** to see the spread of marks across states.")

        # Filters
        b1, b2 = st.columns(2)
        box_sub = b1.selectbox("Select Subject", sorted(df['Subject'].unique()), key='box_sub')
        box_grade = b2.selectbox("Select Grade", sorted(df['Grade'].unique()), key='box_grade')

        # Filter Data
        box_df = df[(df['Subject'] == box_sub) & (df['Grade'] == box_grade)]

        if not box_df.empty:
            # Info Bar for this specific view
            risk_b, target_b = calculate_kpis(box_df)
            st.info(
                f"For {box_sub} - Grade {box_grade}: **{risk_b:.1f}%** Students at Risk | **{target_b:.1f}%** On Target")

            fig_box = px.box(box_df, x='State', y='Obtained Marks', color='State',
                             title=f"Distribution of Marks: {box_sub} (Grade {box_grade})")
            fig_box.update_layout(showlegend=False)
            st.plotly_chart(fig_box, use_container_width=True)
        else:
            st.warning("No data for this combination.")

    # --- TAB 2: HEATMAP ---
    with tab_heat:
        st.subheader("Category Concentration Heatmap")
        st.markdown("Filter by **Grade** and **State** to see which Subjects have the most students in which Category.")

        # Filters
        h1, h2 = st.columns(2)
        heat_state = h1.selectbox("Select State", sorted(df['State'].unique()), key='heat_state')
        heat_grade = h2.selectbox("Select Grade", sorted(df['Grade'].unique()), key='heat_grade')

        # Filter Data
        heat_df = df[(df['State'] == heat_state) & (df['Grade'] == heat_grade)]

        if not heat_df.empty:
            # Pivot: Subject vs Category (Percent)
            heatmap_data = pd.crosstab(heat_df['Subject'], heat_df['Category'], normalize='index') * 100

            fig_heat = px.imshow(heatmap_data, text_auto='.1f', aspect="auto", color_continuous_scale='RdYlGn',
                                 title=f"Student Categories in {heat_state} (Grade {heat_grade})")
            st.plotly_chart(fig_heat, use_container_width=True)

            st.caption("Values represent percentage (%) of students in that category.")
        else:
            st.warning("No data for this combination.")