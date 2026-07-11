import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pension_charts as pc

# 1. IMPORT THE EXPLORER MODULE
from macro_dashboard import render_weighted_dashboard
# ==========================================
# 1. PAGE CONFIGURATION & SETUP
# ==========================================
st.set_page_config(
    page_title="Spain: The Gender Pension Gap",
    page_icon="⚖️",
    layout="wide"
)

# Standardized color palette for the entire app
COLOR_MAP = {'Female': '#636EFA', 'Male': '#EF553B'}

# Semantic palette for the calculator tab (consistent with pension_charts.py):
#   NAVY  = pension amounts (base / final)
#   CORAL = money lost (penalties)
#   GREEN = the "ideal" no-penalty scenario
INK   = "#1F2A44"   # navy — actual pension amounts
CORAL = "#E8635E"   # coral — penalties / money lost
GREEN = "#4CA36A"   # muted green — ideal trajectory
MUTE  = "#7A879E"   # grey — secondary labels
GRID  = "#E7ECF3"

# Hide the Plotly modebar (camera/zoom icons) on every chart in this app
NO_TOOLBAR = {"displayModeBar": False}

# ==========================================
# 2. DATA INGESTION
# ==========================================
# Resolve the CSV relative to THIS file, not the working directory.
# A bare pd.read_csv('clean_retirees_spain.csv') only works when the app happens
# to be launched from the folder containing the CSV — which breaks on deployment.
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DATA_FILENAME = "clean_retirees_spain.csv"

# Look next to app.py first, then a couple of common project layouts.
CANDIDATE_PATHS = [
    APP_DIR / DATA_FILENAME,                    # same folder as app.py
    APP_DIR / "streamlit-app" / DATA_FILENAME,  # app at root, data in subfolder
    APP_DIR.parent / DATA_FILENAME,             # app in subfolder, data at root
    APP_DIR / "data" / DATA_FILENAME,           # data/ subfolder
    Path.cwd() / DATA_FILENAME,                 # working directory (last resort)
]

def _find_data_file():
    for p in CANDIDATE_PATHS:
        if p.exists():
            return p
    return None

@st.cache_data
def load_data(csv_path: str):
    df = pd.read_csv(csv_path)

    # Ensure Sex column is standardized for color mapping
    if 'sex' in df.columns:
        df['sex'] = df['sex'].astype(str).str.capitalize()

    # Pre-calculate childcare brackets for the visualizations
    if 'months_houserwork_childcare' in df.columns:
        bins = [-1, 0, 6, 12]
        labels = ['0 Months', '1-6 Months', '7-12 Months']
        df['childcare_bracket'] = pd.cut(df['months_houserwork_childcare'], bins=bins, labels=labels)

    return df

# Load the data
_data_path = _find_data_file()
if _data_path is None:
    st.error(f"⚠️ Could not find '{DATA_FILENAME}'.")
    st.caption("Looked in these locations:")
    for p in CANDIDATE_PATHS:
        st.caption(f"• {p}")
    st.info(
        f"Fix: place `{DATA_FILENAME}` in the same folder as `app.py` "
        f"(`{APP_DIR}`) and make sure it is committed to the repository "
        "(check that .gitignore is not excluding *.csv)."
    )
    st.stop()

df = load_data(str(_data_path))

# ==========================================
# 3. APP HEADER
# ==========================================
st.title("The Anatomy of Spain's Gender Pension Gap")
st.markdown("""
This diagnostic tool explores the systemic social determinants—such as unpaid caregiving and marital status—that drive the financial disparity between men and women in retirement.
""")
st.markdown("---")

# Create Tabs to separate the EDA, the Calculator, and the Strategy
tab1, tab2, tab3 = st.tabs(["📊 Exploratory Analysis", "🧮 Financial Literacy Calculator", "🌍 Wealth Strategy"])

# ==========================================
# 4. TAB 1: EDA DASHBOARD (The Evidence)
# ==========================================
with tab1:
    st.header("Systemic Drivers of Pension Inequality")
    
    # Row 1: Care Penalty & Marital Status
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("The Unpaid Care Penalty")
        st.markdown("Median pension drops significantly for women performing unpaid care.")
        
        # Aggregation for Care Penalty
        penalty_df = df.groupby(['childcare_bracket', 'sex'], observed=True)['gross_pension_income'].median().reset_index()
        penalty_df = penalty_df.dropna(subset=['gross_pension_income'])
        
        fig1 = px.bar(
            penalty_df, x='childcare_bracket', y='gross_pension_income', color='sex',
            barmode='group', text_auto='.0f', color_discrete_map=COLOR_MAP,
            labels={'childcare_bracket': 'Unpaid Care (Annual)', 'gross_pension_income': 'Median Pension (€)'}
        )
        fig1.update_layout(plot_bgcolor='white', showlegend=False)
        st.plotly_chart(pc.chart_unpaid_care_regression(df), use_container_width=True, config=NO_TOOLBAR, key="care")

    with col2:
        st.subheader("The Marital Divergence")
        st.markdown("Historically, marriage generated a premium for men and a penalty for women.")
        
        marital_pivot = df.pivot_table(index='marital_status', columns='sex', values='gross_pension_income', aggfunc='median')
        fig2 = px.imshow(
            marital_pivot, text_auto='.0f', color_continuous_scale='Blues',
            labels=dict(x="Sex", y="Marital Status", color="Pension (€)")
        )
        st.plotly_chart(pc.chart_marital_dumbbell(df), use_container_width=True, config=NO_TOOLBAR, key="marital")

    st.divider()  # Adds a clean, professional horizontal line
    render_weighted_dashboard(df) # Passes your loaded data into the module
    
    # Row 2: Survivor Benefits
    st.markdown("---")
    st.subheader("The Survivor's Safety Net")
    st.markdown("Women disproportionately rely on high-value survivor benefits to avoid poverty in widowhood.")
    
    df_recipients = df[df['survivors_benefits'] > 0].copy()
    fig3 = px.histogram(
        df_recipients, x="survivors_benefits", color="sex", 
        histnorm="probability density", marginal="box", opacity=0.5,
        color_discrete_map=COLOR_MAP,
        labels={"survivors_benefits": "Survivor's Benefit Amount (€)", "sex": "Sex"}
    )
    fig3.update_layout(barmode='overlay', plot_bgcolor='white')
    st.plotly_chart(pc.chart_survivor_safetynet(df),use_container_width=True, key="survivor", config=NO_TOOLBAR)



# 5. TAB 2: FINANCIAL LITERACY UI (Day 3 Goal)
# ==========================================
with tab2:
    st.header("Personal Pension Projection & Action Plan")
    st.markdown("This tool calculates a hypothetical projection based on historical median data, adjusting for the 'Education Premium' and applying a penalty for time outside the paid labor force.")
    st.markdown("---")
    
    # 1. The Sidebar Inputs (Now with Education)
   # 1. The Sidebar Inputs (Now with Education & Risk)
    with st.sidebar:
        st.header("Calculator Inputs")
        user_gender = st.selectbox("Gender", ["Female", "Male"])
        user_status = st.selectbox("Marital Status", ["Single", "Married", "Divorced", "Widowed"])
        user_education = st.selectbox("Education Level", [
            "Higher Education (University)", 
            "Vocational Training", 
            "Secondary Education", 
            "Primary Education or Below"
        ], index=2) 
        user_inactive = st.slider("Estimated Years Inactive (Caregiving)", 0, 20, 0)

        # Current age — drives the investment horizon on the Wealth Strategy tab
        user_age = st.slider("Your Current Age", 25, 64, 40)
        
        # --- NEW: Investment Risk Tolerance Dropdown ---
        user_risk = st.selectbox("Investment Risk Tolerance", [
            "Aggressive (High Growth)", 
            "Moderate (Balanced)", 
            "Conservative (Lower Risk)"
        ])
    # 2. Dynamic Calculation Engine
    # Get the baseline median for Gender + Marital Status
    try:
        base_df = df[(df['sex'] == user_gender) & (df['marital_status'] == user_status)]
        if not base_df.empty:
            base_pension = base_df['gross_pension_income'].median()
        else:
            base_pension = 18000 # Fallback 
    except:
        base_pension = 18000 
        
    # Apply Rule-Based Education Impact
    edu_multipliers = {
        "Higher Education (University)": 1.605,  # +60.5% premium
        "Secondary Education": 1.0,              # Baseline (0% change)
        "Vocational Training": 0.938,            # -6.2% penalty
        "Primary Education or Below": 0.612      # -38.8% penalty
    }
    edu_mod = edu_multipliers.get(user_education, 1.0)
    edu_impact_value = (base_pension * edu_mod) - base_pension
    adjusted_base = base_pension + edu_impact_value
        
    # Apply Caregiving Penalty.
    # Flat EUR per caregiving year, taken directly from the MEDIAN (quantile)
    # regression coefficient in 03_data_processing.ipynb: each year out of paid
    # work is associated with ~EUR 281 less annual pension for the typical woman.
    # (Median regression is used to stay consistent with the median-based analysis
    #  throughout; OLS gives a similar -EUR 375 as a robustness check.)
    CAREGIVING_PENALTY_PER_YEAR = 281
    total_penalty = CAREGIVING_PENALTY_PER_YEAR * user_inactive
    projected_pension = adjusted_base - total_penalty

    # Calculate projected pension (using max() ensures it never drops below €0)
    projected_pension = max(0, adjusted_base - total_penalty)
    # 3. KPI Display
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Base Demographic Pension", f"€{base_pension:,.0f}")

    # Education impact — premium shows as positive delta, penalty as negative
    if edu_impact_value >= 0:
        col2.metric("Education Premium", f"+€{edu_impact_value:,.0f}",
                    delta=f"+{(edu_mod-1)*100:.0f}%")
    else:
        col2.metric("Education Penalty", f"−€{abs(edu_impact_value):,.0f}",
                    delta=f"−{abs(edu_mod-1)*100:.0f}%", delta_color="inverse")

    if user_inactive > 0:
        care_pct = (total_penalty / adjusted_base * 100) if adjusted_base else 0
        col3.metric("Caregiving Penalty", f"−€{total_penalty:,.0f}",
                    delta=f"−{care_pct:.0f}%", delta_color="inverse")
    else:
        col3.metric("Caregiving Penalty", "€0")

    # Hero metric: the final pension, with the total drop from the base as a delta
    total_drop_pct = ((projected_pension - base_pension) / base_pension * 100) if base_pension else 0
    col4.metric("Projected Annual Pension", f"€{projected_pension:,.0f}",
                delta=f"{total_drop_pct:.0f}% vs. base", delta_color="inverse")
    st.markdown("---")
    
    # 4. Visualizing the Gap
    st.subheader("Visualizing the Gap")
    
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.markdown("**Annual Pension Adjustments**")
        # CHART 1: The Waterfall Deduction (Now includes Education step)
        fig_waterfall = go.Figure(go.Waterfall(
            name="Pension", orientation="v",
            measure=["absolute", "relative", "relative", "total"],
            x=["Base", "Education Impact", "Caregiving Penalty", "Final"],
            textposition="outside",
            text=[f"€{base_pension:,.0f}",
                  f"{'+' if edu_impact_value>=0 else '−'}€{abs(edu_impact_value):,.0f}",
                  f"−€{total_penalty:,.0f}",
                  f"€{projected_pension:,.0f}"],
            y=[base_pension, edu_impact_value, -total_penalty, projected_pension],
            connector={"line": {"color": MUTE}},
            decreasing={"marker": {"color": CORAL}},   # coral = money lost
            increasing={"marker": {"color": GREEN}},   # green = education premium
            totals={"marker": {"color": INK}}          # navy = actual pension amounts
        ))
        fig_waterfall.update_layout(
            plot_bgcolor='white',
            showlegend=False,
            font=dict(color=INK),
            yaxis=dict(gridcolor=GRID),
            margin=dict(t=30, b=40, l=40, r=40)
        )
        st.plotly_chart(fig_waterfall, use_container_width=True, config=NO_TOOLBAR)

    with chart_col2:
        st.markdown("**Cumulative Purchasing Power** _(2% inflation assumed)_")
        # CHART 2: The 20-Year Cumulative Loss (Adjusted for Inflation)
        years = list(range(1, 21))
        inflation_rate = 0.02  # ECB 2% target

        cumulative_ideal = []
        cumulative_projected = []
        sum_ideal = 0
        sum_projected = 0
        for y in years:
            real_ideal = adjusted_base / ((1 + inflation_rate) ** y)
            real_projected = projected_pension / ((1 + inflation_rate) ** y)
            sum_ideal += real_ideal
            sum_projected += real_projected
            cumulative_ideal.append(sum_ideal)
            cumulative_projected.append(sum_projected)

        # The wedge between the two lines IS the money lost to the care penalty.
        fig_area = go.Figure()
        # Projected (lower) line first — nothing filled beneath it
        fig_area.add_trace(go.Scatter(
            x=years, y=cumulative_projected, name="Projected Trajectory",
            mode="lines", line=dict(color=CORAL, width=3),
            hovertemplate="Year %{x}: €%{y:,.0f}<extra>Projected</extra>",
        ))
        # Ideal (upper) line — fill DOWN to the projected line = the loss wedge
        fig_area.add_trace(go.Scatter(
            x=years, y=cumulative_ideal, name="Ideal (No Care Penalty)",
            mode="lines", line=dict(color=GREEN, width=3),
            fill="tonexty", fillcolor="rgba(232,99,94,0.18)",
            hovertemplate="Year %{x}: €%{y:,.0f}<extra>Ideal</extra>",
        ))

        # Annotate the final-year cumulative loss (the wedge width at year 20)
        final_loss = cumulative_ideal[-1] - cumulative_projected[-1]
        mid_y = (cumulative_ideal[-1] + cumulative_projected[-1]) / 2
        if final_loss > 500:  # only annotate when there's a visible gap
            fig_area.add_annotation(
                x=years[-1], y=mid_y,
                text=f"≈€{final_loss:,.0f}<br>lost by year 20",
                showarrow=True, arrowhead=2, arrowcolor=CORAL,
                ax=-70, ay=-10, font=dict(size=12, color=CORAL),
                align="center", bgcolor="rgba(255,255,255,0.85)",
            )

        # Cap the y-axis to the data (not a fixed 600k) so the gap is visible.
        ymax = max(cumulative_ideal) * 1.15
        fig_area.update_layout(
            plot_bgcolor='white',
            font=dict(color=INK),
            xaxis=dict(title="Year", gridcolor=GRID),
            yaxis=dict(title="Real Pension Value (€)", range=[0, ymax], gridcolor=GRID),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(t=30, b=40, l=60, r=40),
        )
        st.plotly_chart(fig_area, use_container_width=True, config=NO_TOOLBAR)

    st.markdown("---")
   

   # 5. Personalized Financial Advice Engine (BALANCED GRID UI)
    st.markdown("---")
    st.header("💡 Your Personalized Action Plan")
    st.markdown("Based on your inputs, we have identified key structural vulnerabilities and specific, actionable steps to secure your financial future.")
    st.write("")

    # --- Quantify the lifetime cost of the gap (assume 20 years of retirement) ---
    RETIREMENT_YEARS = 20
    annual_gap = base_pension - projected_pension          # €/yr below the demographic base
    lifetime_gap = annual_gap * RETIREMENT_YEARS            # total over retirement
    lifetime_care = total_penalty * RETIREMENT_YEARS        # caregiving portion alone

    if annual_gap > 0:
        m1, m2, m3 = st.columns(3)
        m1.metric("Annual Shortfall", f"−€{annual_gap:,.0f}",
                  help="How far your projected pension falls below the demographic base.")
        m2.metric("Lifetime Cost", f"−€{lifetime_gap:,.0f}",
                  help=f"Annual shortfall × {RETIREMENT_YEARS} years of retirement.")
        if total_penalty > 0:
            m3.metric("Caregiving Alone", f"−€{lifetime_care:,.0f}",
                      help=f"The caregiving penalty compounded over {RETIREMENT_YEARS} years.")
        st.caption(
            "The **total shortfall** above combines every factor (education + caregiving). "
            "The cards below break out each driver on its own — so the caregiving figure there "
            "is a subset of the total, not a different estimate of it."
        )
        st.write("")


    # We wrap each card in a mini-function so the text is safely hardcoded
    def render_edu_card():
        with st.container(border=True):
            st.markdown("#### 🎓 The Education Gap")
            st.markdown("<span style='color: #555555;'>*\"Without the 'pension premium' afforded by higher education, you are highly exposed to inflation risk in retirement.\"*</span>", unsafe_allow_html=True)
            st.write("")
            st.success("**Action Step:** Focus heavily on eliminating high-interest debt before retirement age. Explore state-sponsored upskilling programs to maximize your earning years now.")

    def render_care_card():
        with st.container(border=True):
            st.markdown(f"#### ⏱️ The Caregiving Toll (−€{total_penalty:,.0f}/yr)")
            st.markdown(f"<span style='color: #555555;'>*\"Your {user_inactive} years of unpaid care translate to roughly <b>−€{lifetime_care:,.0f}</b> over a 20-year retirement.\"*</span>", unsafe_allow_html=True)
            st.write("")
            st.success("**Action Step:** Investigate voluntary pension top-ups or specific government 'caregiving credits' designed to bridge gaps caused by workforce absence.")

    def render_marriage_card():
        with st.container(border=True):
            st.markdown("#### 💍 The Marriage Discrepancy")
            st.markdown("<span style='color: #555555;'>*\"Historical data shows married women face a structural pension penalty compared to single women due to traditional domestic role assumptions.\"*</span>", unsafe_allow_html=True)
            st.write("")
            st.success("**Action Step:** Ensure equitable retirement savings discussions with your partner. Consider establishing a private ETF portfolio exclusively in your own name.")

    def render_safety_card():
        with st.container(border=True):
            st.markdown("#### 🛡️ Safety Net Review")
            st.markdown("<span style='color: #555555;'>*\"Statistically, divorced and widowed women fall into the most vulnerable retirement income brackets.\"*</span>", unsafe_allow_html=True)
            st.write("")
            st.success("**Action Step:** Thoroughly review your eligibility for survivor's benefits or pension splitting. Do not assume the state applies these adjustments automatically.")

    # Check which cards apply based on the user's inputs
    active_cards = []
    if user_education in ["Primary Education or Below", "Secondary Education"]:
        active_cards.append(render_edu_card)
    if user_inactive > 0:
        active_cards.append(render_care_card)
    if user_gender == "Female" and user_status == "Married":
        active_cards.append(render_marriage_card)
    if user_status in ["Divorced", "Widowed"] and user_gender == "Female":
        active_cards.append(render_safety_card)

    # Distribute the active cards dynamically across 2 columns
    cols = st.columns(2)
    for i, card_function in enumerate(active_cards):
        with cols[i % 2]: # This math operator alternates between column 0 and column 1
            card_function()

# ==========================================
# 6. TAB 3: UNIVERSAL WEALTH STRATEGY
# ==========================================
with tab3:
    st.header("The Imperative for Independent Wealth")
    st.markdown("While personalized actions are critical, structural pension gaps require a proactive, universal approach to building passive income.")
    st.markdown("---")

    # Richer ETF database: each profile maps to fund facts + an assumed
    # long-run annual return used purely for the educational projection below.
    etf_database = {
        "Aggressive (High Growth)": {
            "name": "Vanguard FTSE All-World UCITS ETF",
            "ticker": "VWCE",
            "asset": "Global equities (developed + emerging)",
            "asset_short": "Equities",
            "return": 0.07,      # 7% assumed long-run nominal return
            "fee": 0.0022,       # 0.22% TER
            "risk": "Higher volatility, highest long-run growth potential",
        },
        "Moderate (Balanced)": {
            "name": "VanEck Dev. Markets Dividend Leaders ETF",
            "ticker": "TDIV",
            "asset": "Global dividend-paying equities",
            "asset_short": "Dividends",
            "return": 0.05,      # 5%
            "fee": 0.0038,       # 0.38% TER
            "risk": "Moderate volatility, blend of income and growth",
        },
        "Conservative (Lower Risk)": {
            "name": "iShares Core € Corp Bond UCITS ETF",
            "ticker": "IEAC",
            "asset": "Euro investment-grade corporate bonds",
            "asset_short": "Bonds",
            "return": 0.03,      # 3%
            "fee": 0.0020,       # 0.20% TER
            "risk": "Lower volatility, capital preservation focus",
        },
    }
    etf = etf_database.get(user_risk, etf_database["Aggressive (High Growth)"])

    # ----- Row 1: context + ETF detail card -----
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("The Systemic Reality")
        st.markdown("**State pensions across Europe are increasingly strained.** Relying solely on state-sponsored retirement leaves you highly exposed to demographic shifts and inflation.")
        st.markdown("To build true financial independence and offset systemic inequalities, you must create passive income streams completely independent of your employment history.")

    with col2:
        st.subheader("Your Strategic Starting Point")
        with st.container(border=True):
            st.info(f"Based on your **{user_risk}** profile, a foundation fund to research would be:")
            st.subheader(f"📈 {etf['name']} ({etf['ticker']})")
            d1, d2, d3 = st.columns(3)
            d1.metric("Assumed annual return", f"{etf['return']*100:.0f}%",
                      help="Illustrative long-run nominal return for this asset class — not a guarantee.")
            d2.metric("Expense ratio (TER)", f"{etf['fee']*100:.2f}%",
                      help="Annual fund cost.")
            d3.metric("Asset class", etf["asset_short"],
                      help=etf["asset"])
            st.caption(f"Risk profile: {etf['risk']}")
            st.markdown("*(Note: This is for educational financial literacy, not professional financial advice.)*")

    st.markdown("---")

    # ----- Row 2: compound-growth projection tying the gap to the ETF -----
    st.subheader("Closing the Gap: What If You Invested the Shortfall?")

    years_to_retire = max(1, 65 - user_age)
    monthly_gap = max(0.0, annual_gap) / 12.0   # invest the annual shortfall, monthly
    r_month = etf["return"] / 12.0

    if monthly_gap <= 0:
        st.success("Your projected pension already matches the demographic base — no shortfall to invest. Try a profile with a caregiving or education penalty to see the compounding effect.")
    else:
        # Future value of a monthly contribution annuity, plus total contributed
        balances, contributed = [], []
        bal = 0.0
        for m in range(1, years_to_retire * 12 + 1):
            bal = bal * (1 + r_month) + monthly_gap
            if m % 12 == 0:
                balances.append(bal)
                contributed.append(monthly_gap * m)
        yrs = list(range(1, years_to_retire + 1))

        final_bal = balances[-1]
        final_contrib = contributed[-1]
        growth = final_bal - final_contrib

        k1, k2, k3 = st.columns(3)
        k1.metric("You'd invest", f"€{monthly_gap:,.0f}/mo",
                  help="The annual pension shortfall, spread monthly.")
        k2.metric(f"Value at 65 ({years_to_retire} yrs)", f"€{final_bal:,.0f}")
        k3.metric("Growth on top of contributions", f"+€{growth:,.0f}",
                  help="Compounding above what you put in.")

        fig_invest = go.Figure()
        fig_invest.add_trace(go.Scatter(
            x=yrs, y=contributed, name="Total contributed",
            mode="lines", line=dict(color=MUTE, width=2, dash="dot"),
            hovertemplate="Year %{x}: €%{y:,.0f} contributed<extra></extra>",
        ))
        fig_invest.add_trace(go.Scatter(
            x=yrs, y=balances, name="Portfolio value",
            mode="lines", line=dict(color=GREEN, width=3),
            fill="tonexty", fillcolor="rgba(76,163,106,0.15)",
            hovertemplate="Year %{x}: €%{y:,.0f}<extra></extra>",
        ))
        fig_invest.add_annotation(
            x=yrs[-1], y=final_bal,
            text=f"€{final_bal:,.0f}", showarrow=True, arrowhead=2,
            arrowcolor=GREEN, ax=-55, ay=-25,
            font=dict(size=13, color=INK), bgcolor="rgba(255,255,255,0.85)",
        )
        fig_invest.update_layout(
            plot_bgcolor="white", font=dict(color=INK),
            xaxis=dict(title="Years invested", gridcolor=GRID),
            yaxis=dict(title="Value (€)", gridcolor=GRID),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(t=30, b=40, l=60, r=40),
        )
        st.plotly_chart(fig_invest, use_container_width=True, config=NO_TOOLBAR)
        st.caption(
            f"Illustrative: investing your €{annual_gap:,.0f} annual shortfall at a {etf['return']*100:.0f}% "
            f"assumed return until age 65. The shaded area is compound growth above your contributions. "
            "Returns are not guaranteed; this is educational, not financial advice."
        )