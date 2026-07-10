# --- 4. Deep Dive & Recommendations ---
st.markdown("---")
st.title("Beyond the Gap: Financial Resilience & Actionable Steps")

# Create tabs to organize the final sections
tab1, tab2 = st.tabs(["Data Insights: The Human Impact", "Strategic Recommendations"])

with tab1:
    st.markdown("### The Reality of Material Deprivation")
    st.markdown("A lower gross pension directly impacts a retiree's financial risk profile and daily living standards.")
    
    # Example Insight 1: Difficulty Paying Bills (PMG3)
    # Assuming PMG3 is mapped to readable categories (e.g., 'With great difficulty', 'Easily', etc.)
    if 'PMG3' in df.columns:
        fig_bills = px.histogram(
            filtered_df, 
            x="PMG3", 
            color="Gender", 
            barmode="group",
            title="Difficulty Making Ends Meet by Gender",
            labels={"PMG3": "Self-Reported Difficulty", "count": "Number of Retirees"}
        )
        st.plotly_chart(fig_bills, use_container_width=True)

    # Example Insight 2: Facing Unexpected Expenses (PD060)
    # Assuming PD060 is binary (e.g., 'Yes', 'No')
    if 'PD060' in df.columns:
        fig_expenses = px.pie(
            filtered_df, 
            names="PD060", 
            facet_col="Gender",
            title="Capacity to Face Unexpected Financial Expenses",
            hole=0.4
        )
        st.plotly_chart(fig_expenses, use_container_width=True)

with tab2:
    st.markdown("### Data-Driven Recommendations")
    st.markdown("Based on the systemic drivers identified in this dashboard, the following interventions are recommended to mitigate the gender pension gap:")
    
    st.info("**1. Structural Policy: Pension Credits for Care Work**\n\nThe data explicitly links the pension gap to reduced years worked (`PL200`). Implementing or expanding state pension credits for time spent out of the workforce for child-rearing or eldercare would directly address the root cause of the deficit.")
    
    st.info("**2. Private Sector Intervention: Accelerated Financial Onboarding**\n\nCorporate benefits programs must recognize that women face a compressed timeline for wealth accumulation. Employers should offer targeted financial literacy and aggressive matching for supplementary pension schemes early in female employees' careers.")
    
    st.info("**3. Social Safety Net: Targeted Subsidies**\n\nThe material deprivation metrics (`PD060`, `PMG3`) show that female retirees are at a higher risk of financial insolvency. Subsidizing utility costs or healthcare for the lowest pension quartile would provide immediate relief for the demographic most heavily impacted by the systemic gap.")