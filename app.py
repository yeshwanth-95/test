import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

# -----------------------------------------------------------------------------
# 1. Page Configuration & Session State
# -----------------------------------------------------------------------------
st.set_page_config(page_title="eVidyaloka Dashboard", layout="wide", page_icon="🎓")

if 'current_view' not in st.session_state:
    st.session_state['current_view'] = 'Home'


def set_view(view_name):
    st.session_state['current_view'] = view_name
    st.rerun()


# -----------------------------------------------------------------------------
# 2. Data Loading & Preprocessing
# -----------------------------------------------------------------------------
@st.cache_data
def load_data():
    # User path - Update if moving files
    file_path = 'Test7.csv'
    # Fallback for local testing if path differs
    try:
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        return None
    return df


df = load_data()

# File Upload Fallback
if df is None:
    st.sidebar.warning("File not found. Please upload 'Test7.csv'.")
    uploaded_file = st.sidebar.file_uploader("Upload CSV", type=["csv"])
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
    else:
        st.stop()

# --- Pre-calculate Relative Performance (Value Add) ---
state_avgs = df.groupby('State')['Obtained Marks'].mean()


def calculate_relative_impact(sub_df):
    # Compares donor's avg in a state vs that state's general avg
    diffs = []
    weights = []
    for state in sub_df['State'].unique():
        donor_state_avg = sub_df[sub_df['State'] == state]['Obtained Marks'].mean()
        state_baseline = state_avgs.get(state, 0)
        count = len(sub_df[sub_df['State'] == state])
        diffs.append(donor_state_avg - state_baseline)
        weights.append(count)
    if sum(weights) == 0: return 0
    return np.average(diffs, weights=weights)


donor_impact = df.groupby('Donor').apply(calculate_relative_impact).reset_index(name='Relative Impact')
donor_impact = donor_impact.sort_values(by='Relative Impact', ascending=False)

# -----------------------------------------------------------------------------
# 3. Sidebar
# -----------------------------------------------------------------------------
st.sidebar.title("Navigation")
if st.session_state['current_view'] != 'Home':
    if st.sidebar.button("🏠 Back to Home", use_container_width=True):
        set_view('Home')
    st.sidebar.divider()

st.sidebar.info(f"Viewing: **{st.session_state['current_view']}**")

# -----------------------------------------------------------------------------
# 4. VIEW: HOMEPAGE
# -----------------------------------------------------------------------------
if st.session_state['current_view'] == 'Home':
    st.title("🎓 Student Performance Hub")
    st.markdown("### Executive Summary (Baseline Data)")

    # Metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Students", f"{len(df):,}")
    m2.metric("Avg Score (All)", f"{df['Obtained Marks'].mean():.2f} / 10")
    m3.metric("Critical Fail (<30%)", f"{len(df[df['Obtained Marks'] <= 3]):,} Students", delta_color="inverse")
    m4.metric("Top State", "Tamil Nadu (4.54)")

    st.divider()

    # Navigation Cards
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.subheader("📍 Geographic Insights")
            st.caption("State vs State, North vs South, Centre Drill-down")
            if st.button("Explore Geography ➡️", key='geo'): set_view('Geographic')

        with st.container(border=True):
            st.subheader("🔍 Deep Dive & Distributions")
            st.caption("Histograms, Boxplots, and Granular Analysis")
            if st.button("Explore Deep Dive ➡️", key='dist'): set_view('Distributions')

    with col2:
        with st.container(border=True):
            st.subheader("📈 Academic Trends")
            st.caption("Subject Difficulty, Grade Progression, Correlations")
            if st.button("Explore Academics ➡️", key='acad'): set_view('Academic')

        with st.container(border=True):
            st.subheader("💰 Donor Impact (Advanced)")
            st.caption("Raw Performance vs. Relative 'Value Add'")
            if st.button("Explore Donors ➡️", key='don'): set_view('Donors')

# -----------------------------------------------------------------------------
# 5. VIEW: GEOGRAPHIC
# -----------------------------------------------------------------------------
elif st.session_state['current_view'] == 'Geographic':
    st.title("📍 Geographic Performance")

    # State Bar Chart
    st.subheader("1. State Rankings")
    state_avg = df.groupby('State')['Obtained Marks'].mean().reset_index().sort_values(by='Obtained Marks',
                                                                                       ascending=False)
    fig1 = px.bar(state_avg, x='State', y='Obtained Marks', color='Obtained Marks',
                  color_continuous_scale='Blues', text_auto='.2f', title="Average Marks by State")
    st.plotly_chart(fig1, use_container_width=True)

    # Centre Drill Down
    st.subheader("2. Centre Drill-down")
    c_state = st.selectbox("Select State", state_avg['State'].unique())
    c_data = df[df['State'] == c_state]
    c_avg = c_data.groupby('Centre Name')['Obtained Marks'].mean().reset_index().sort_values(by='Obtained Marks',
                                                                                             ascending=False).head(20)
    fig2 = px.bar(c_avg, x='Centre Name', y='Obtained Marks', color='Obtained Marks',
                  color_continuous_scale='Greens', title=f"Top 20 Centres in {c_state}")
    st.plotly_chart(fig2, use_container_width=True)

# -----------------------------------------------------------------------------
# 6. VIEW: ACADEMIC
# -----------------------------------------------------------------------------
elif st.session_state['current_view'] == 'Academic':
    st.title("📈 Academic Trends")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Subject Difficulty")
        sub_avg = df.groupby('Subject')['Obtained Marks'].mean().reset_index().sort_values(by='Obtained Marks')
        fig_sub = px.bar(sub_avg, x='Subject', y='Obtained Marks', color='Subject', text_auto='.2f',
                         title="Average Marks by Subject")
        st.plotly_chart(fig_sub, use_container_width=True)
        st.info("💡 **Insight:** Math is the universal bottleneck.")

    with col2:
        st.subheader("Grade Progression")
        grade_avg = df.groupby('Grade')['Obtained Marks'].mean().reset_index()
        fig_grade = px.line(grade_avg, x='Grade', y='Obtained Marks', markers=True, title="Avg Marks vs Grade")
        fig_grade.update_layout(xaxis=dict(type='category'))
        st.plotly_chart(fig_grade, use_container_width=True)
        st.info("💡 **Insight:** Notice the dip at Grade 8.")

    st.divider()

    st.subheader("🔗 Subject Correlations (The 'English Effect')")
    # Pivot for correlation
    if df['Student ID'].nunique() < len(df):
        stu_pivot = df.pivot_table(index='Student ID', columns='Subject', values='Obtained Marks')
        corr = stu_pivot.corr()
        fig_corr = px.imshow(corr, text_auto='.2f', color_continuous_scale='RdBu_r', title="Subject Score Correlations")
        st.plotly_chart(fig_corr, use_container_width=True)
        st.markdown(
            "**Observation:** High correlation (0.46) between English and Math suggests language barriers affect Math scores.")
    else:
        st.warning("Not enough overlapping student data for correlation analysis.")

# -----------------------------------------------------------------------------
# 7. VIEW: DISTRIBUTIONS
# -----------------------------------------------------------------------------
elif st.session_state['current_view'] == 'Distributions':
    st.title("🔍 Deep Dive Analysis")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("State Consistency (Box Plot)")
        fig_box = px.box(df, x='State', y='Obtained Marks', color='State', title="Spread of Marks by State")
        fig_box.update_layout(showlegend=False)
        st.plotly_chart(fig_box, use_container_width=True)

    with col2:
        st.subheader("Subject Weakness Heatmap")
        heatmap_data = pd.crosstab(df['Subject'], df['Category'], normalize='index') * 100
        fig_heat = px.imshow(heatmap_data, text_auto='.1f', color_continuous_scale='RdYlGn',
                             title="% of Students in Categories")
        st.plotly_chart(fig_heat, use_container_width=True)

    st.subheader("Interactive Histogram")
    h_col1, h_col2, h_col3 = st.columns(3)
    sel_st = h_col1.selectbox("State", sorted(df['State'].unique()))
    sel_cen = h_col2.selectbox("Centre", sorted(df[df['State'] == sel_st]['Centre Name'].unique()))
    sel_sub = h_col3.selectbox("Subject",
                               sorted(df[(df['State'] == sel_st) & (df['Centre Name'] == sel_cen)]['Subject'].unique()))

    hist_data = df[(df['State'] == sel_st) & (df['Centre Name'] == sel_cen) & (df['Subject'] == sel_sub)]
    if not hist_data.empty:
        fig_hist = px.histogram(hist_data, x='Obtained Marks', nbins=11, range_x=[-0.5, 10.5],
                                title=f"Distribution: {sel_sub} in {sel_cen}", color_discrete_sequence=['#636EFA'])
        fig_hist.update_layout(bargap=0.2)
        st.plotly_chart(fig_hist, use_container_width=True)

# -----------------------------------------------------------------------------
# 8. VIEW: DONORS
# -----------------------------------------------------------------------------
elif st.session_state['current_view'] == 'Donors':
    st.title("💰 Donor Impact Analysis")

    tab1, tab2 = st.tabs(["Raw Performance", "Relative Value-Add (New!)"])

    with tab1:
        st.subheader("Top Donors by Raw Score")
        donor_raw = df.groupby('Donor')['Obtained Marks'].mean().reset_index().sort_values(by='Obtained Marks',
                                                                                           ascending=False).head(15)
        fig_raw = px.bar(donor_raw, x='Obtained Marks', y='Donor', orientation='h', title="Raw Avg Marks",
                         color='Obtained Marks')
        st.plotly_chart(fig_raw, use_container_width=True)

    with tab2:
        st.subheader("True Impact (Relative to State Baseline)")
        st.markdown("""
        **Why this matters:** A donor operating in a low-performing state (e.g., Uttarakhand) works harder than one in a high-performing state (e.g., Tamil Nadu). 
        This chart shows performance **above or below the local state average**.
        """)

        # Color logic: Green for positive impact, Red for negative
        donor_impact['Color'] = donor_impact['Relative Impact'].apply(lambda x: 'Positive' if x > 0 else 'Negative')

        fig_rel = px.bar(donor_impact.head(20), x='Relative Impact', y='Donor', orientation='h',
                         color='Color', color_discrete_map={'Positive': 'green', 'Negative': 'red'},
                         title="Donor Performance vs. State Average (Value Add)")
        st.plotly_chart(fig_rel, use_container_width=True)
        st.success("✅ **Insight:** Donors like 'L&T InfoTech' are adding significant value despite low raw scores!")