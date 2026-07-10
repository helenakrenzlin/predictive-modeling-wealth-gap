import streamlit as st
import plotly.express as px
import pandas as pd 
import numpy as np
import plotly.graph_objects as go
import pension_charts as pc

# --- ADD THIS LINE EXACTLY HERE ---
st.set_page_config(page_title="Anatomy of the Pension Gap", layout="wide")
# 1. WE DEFINE THE FUNCTION AND PASS IN 'df'
def render_weighted_dashboard(df):
    
    # Everything below here MUST be indented so Python knows it belongs to the function!
    st.subheader("🇪🇸 Macroeconomic Pension Explorer")
    st.markdown("This chart uses the `cross_sectional_weight` (Expansion Factor) to scale the survey data up to represent the true macroeconomic reality of the Spanish population.")

    # --- 3. Data Preparation ---
    # --- 3. Data Preparation & Bracket Engineering ---
    app_df = df.copy()
    app_df['sex'] = app_df['sex'].astype(str).str.capitalize()
    color_theme = {'Female': '#00828A', 'Male': '#F2B705'}

    # 1. Create clear, readable Income Brackets
    bins = [0, 10000, 20000, 30000, 40000, 50000, float('inf')]
    labels = ['< €10k', '€10k - €20k', '€20k - €30k', '€30k - €40k', '€40k - €50k', '> €50k']
    app_df['income_bracket'] = pd.cut(app_df['gross_pension_income'], bins=bins, labels=labels)

    # 2. Pre-calculate the exact population sums so we can do the percentage math
    # This groups the data and un-stacks it so Female and Male are side-by-side columns
    grouped_data = app_df.groupby(['income_bracket', 'sex'])['cross_sectional_weight'].sum().unstack(fill_value=0)
    
    # Calculate the % of women in each bracket
    grouped_data['Total'] = grouped_data['Female'] + grouped_data['Male']
    grouped_data['Female_Share_Pct'] = (grouped_data['Female'] / grouped_data['Total']) * 100

    # --- 4. Build the Dual-Axis Chart ---
    # We use make_subplots to unlock the right-hand Y-axis
    from plotly.subplots import make_subplots
    import plotly.graph_objects as go

    fig_macro = make_subplots(specs=[[{"secondary_y": True}]])

    # Add Female Bars
    fig_macro.add_trace(
        go.Bar(x=grouped_data.index, y=grouped_data['Female'], name='Female', marker_color=color_theme['Female']),
        secondary_y=False,
    )
    # Add Male Bars
    fig_macro.add_trace(
        go.Bar(x=grouped_data.index, y=grouped_data['Male'], name='Male', marker_color=color_theme['Male']),
        secondary_y=False,
    )
    # Add the Percentage Line
    fig_macro.add_trace(
        go.Scatter(
            x=grouped_data.index, 
            y=grouped_data['Female_Share_Pct'], 
            name='% Female Share',
            mode='lines+markers', 
            line=dict(color='#E55934', width=3, dash='dot'), # A contrasting highlight color
            marker=dict(size=8)
        ),
        secondary_y=True,
    )

    # --- 5. Clean Layout Styling ---
    fig_macro.update_layout(
        barmode='group',
        title="Spanish Retiree Population by Income Bracket",
        height=550,                           
        margin=dict(l=60, r=60, t=60, b=50),  
        plot_bgcolor='white',
        paper_bgcolor='white',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1), # Moves legend to top
        bargap=0.15,               
        bargroupgap=0.05           
    )

    # Format the Left Y-Axis (Population Count)
    fig_macro.update_yaxes(
        title_text="Total Population", 
        showgrid=True, 
        gridcolor='lightgrey', 
        secondary_y=False
    )
    
    # Format the Right Y-Axis (Percentage)
    fig_macro.update_yaxes(
        title_text="Female Share of Bracket (%)", 
        range=[0, 105], # Locks the percentage scale from 0 to 100
        showgrid=False, # Hides the secondary gridlines so it doesn't look messy
        secondary_y=True
    )

    # --- 6. Render in Streamlit ---
    st.plotly_chart(pc.chart_macro_explorer(df), use_container_width=True)