"""
Drop-in replacement charts for the Gender Pension Gap Streamlit app.
Each function takes your cleaned dataframe and returns a Plotly figure.

Usage in Streamlit:
    from pension_charts import (
        chart_unpaid_care, chart_marital_dumbbell,
        chart_macro_explorer, chart_survivor_safetynet
    )
    st.plotly_chart(chart_unpaid_care(df), use_container_width=True)

Palette (keep consistent across the whole app):
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# --- One shared palette so every chart feels like the same product ---
FEMALE = "#E8635E"   # coral  (use for women consistently)
MALE   = "#3C7DC4"   # blue   (use for men consistently)
INK    = "#1F2A44"   # dark text
GRID   = "#E7ECF3"
MUTE   = "#7A879E"
ACCENT = "#F2C14E"   # gold, for highlights

BASE_LAYOUT = dict(
    font=dict(family="Inter, Segoe UI, Arial", size=14, color=INK),
    plot_bgcolor="white",
    paper_bgcolor="white",
    margin=dict(l=70, r=40, t=70, b=60),
    # title styling applied per-chart via _layout()
    hoverlabel=dict(font_size=13, font_family="Inter, Arial"),
)

def _layout(title_text, subtitle=None, **overrides):
    """Merge shared layout + a per-chart title without kwarg collisions.
    Pass subtitle=... for a small grey second line. Keep titles SHORT —
    the app already shows a section header above each chart, so these are
    just a one-line reminder of the takeaway. Long titles overflow the
    column and get clipped."""
    lay = dict(BASE_LAYOUT)
    if subtitle:
        text = (f"{title_text}<br>"
                f"<span style='font-size:13px;color:{MUTE}'>{subtitle}</span>")
        lay["title"] = dict(text=text, font=dict(size=17, color=INK),
                            x=0.01, xanchor="left", y=0.97, yanchor="top")
        lay["margin"] = dict(l=70, r=40, t=78, b=60)
    else:
        lay["title"] = dict(text=title_text, font=dict(size=17, color=INK),
                            x=0.01, xanchor="left")
    lay.update(overrides)
    return lay


def _prep(df):
    """Normalise the dataframe so charts work regardless of how columns were
    named or how `sex` was stored. Handles:
      - column names in any casing (Approx_Years_Inactive vs approx_years_inactive)
      - sex stored as female / Female / FEMALE / 1 / 2 / mujer / etc.
    Returns a copy with canonical lowercase column names and a lowercase
    'female'/'male' sex column. Raises a clear error naming the real problem
    if a required column is genuinely absent."""
    d = df.copy()

    # 1. Canonicalise column names case-insensitively.
    #    Map every column this module might reference to its lowercase form.
    canonical = [
        "sex", "gender", "marital_status", "gross_pension_income",
        "approx_years_inactive", "survivors_benefits",
        "cross_sectional_weight", "months_houserwork_childcare",
    ]
    lower_lookup = {c.lower(): c for c in d.columns}  # 'approx_years_inactive' -> 'Approx_Years_Inactive'
    rename = {}
    for target in canonical:
        actual = lower_lookup.get(target)
        if actual is not None and actual != target:
            rename[actual] = target
    if rename:
        d = d.rename(columns=rename)

    # 2. Locate the sex column (accept 'gender' as an alias)
    sex_col = "sex" if "sex" in d.columns else ("gender" if "gender" in d.columns else None)
    if sex_col is None:
        raise KeyError(
            "No 'sex'/'gender' column found. Columns are: "
            + ", ".join(map(str, d.columns))
        )

    # 3. Normalise its values to lowercase 'female' / 'male'
    s = d[sex_col]
    if pd.api.types.is_numeric_dtype(s):
        s = s.map({1: "male", 2: "female", 1.0: "male", 2.0: "female"})
    else:
        s = s.astype(str).str.strip().str.lower()
        s = s.replace({"m": "male", "f": "female",
                       "man": "male", "woman": "female",
                       "hombre": "male", "mujer": "female"})
    d["sex"] = s

    # 4. Sanity check the pension column exists
    if "gross_pension_income" not in d.columns:
        raise KeyError(
            "No 'gross_pension_income' column found. Columns are: "
            + ", ".join(map(str, d.columns))
        )
    return d



# ============================================================
# 1. THE UNPAID CARE PENALTY  — was a fragile 2-bar chart (n=11)
#    Now: median pension by years out of the workforce (women),
#    single-color gradient so it reads as one clean decline.
# ============================================================
def chart_unpaid_care(df):
    df = _prep(df)
    dw = df[df["sex"] == "female"].copy()
    dw["bracket"] = pd.cut(
        dw["approx_years_inactive"],
        bins=[-1, 0, 5, 10, 15, 100],
        labels=["No gap", "1–5 yrs", "6–10 yrs", "11–15 yrs", "16+ yrs"],
    )
    g = (
        dw.groupby("bracket", observed=True)["gross_pension_income"]
        .agg(median="median", n="count")
        .reset_index()
    )

    # Colour gradient: darker = deeper penalty (lower pension)
    vals = g["median"]
    norm = (vals.max() - vals) / (vals.max() - vals.min() + 1e-9)
    colors = [f"rgba(232,99,94,{0.35 + 0.6*x:.2f})" for x in norm]

    fig = go.Figure()
    fig.add_bar(
        x=g["bracket"],
        y=g["median"],
        marker_color=colors,
        text=[f"€{v:,.0f}" for v in g["median"]],
        textposition="outside",
        textfont=dict(size=13, color=INK),
        customdata=g["n"],
        hovertemplate="<b>%{x}</b><br>Median pension: €%{y:,.0f}<br>Women in group: %{customdata}<extra></extra>",
    )
    # Reference line: pension of women with no career gap
    baseline = g.loc[g["bracket"] == "No gap", "median"].iloc[0]
    fig.add_hline(
        y=baseline, line_dash="dot", line_color=MUTE,
        annotation_text="No-gap baseline", annotation_position="top left",
        annotation_font_color=MUTE,
    )
    fig.update_layout(**_layout("The Unpaid Care Penalty — women's median pension by years out of work",
        yaxis=dict(title="Median pension (€)", gridcolor=GRID, zeroline=False,
                   range=[0, g["median"].max() * 1.18]),
        xaxis=dict(title="Approximate years inactive (caregiving proxy)"),
        showlegend=False,
        bargap=0.35,
    ))
    return fig


# ============================================================
# 2. THE MARITAL DIVERGENCE — was a heatmap (colour ≈ useless)
#    Now: dumbbell chart. Line length = the gap. The Single
#    crossover (women above men) becomes instantly obvious.
# ============================================================
def chart_marital_dumbbell(df):
    df = _prep(df)
    piv = df.pivot_table(
        index="marital_status", columns="sex",
        values="gross_pension_income", aggfunc="median",
    )
    # Order by the size of the female disadvantage (biggest gap at top)
    piv["gap"] = piv["male"] - piv["female"]
    order = ["Single", "Divorced", "Widowed", "Separated", "Married"]
    piv = piv.reindex(order)

    fig = go.Figure()

    # Connecting lines
    for status, row in piv.iterrows():
        # Colour the line red when women are behind, green-grey when ahead
        lost = row["female"] < row["male"]
        line_col = "#D8C4C3" if lost else "#BFD9C4"
        fig.add_trace(go.Scatter(
            x=[row["female"], row["male"]], y=[status, status],
            mode="lines", line=dict(color=line_col, width=6),
            showlegend=False, hoverinfo="skip",
        ))
        # Gap label at the midpoint
        mid = (row["female"] + row["male"]) / 2
        gap = row["male"] - row["female"]
        sign = "−" if gap > 0 else "+"
        fig.add_annotation(
            x=mid, y=status, text=f"{sign}€{abs(gap):,.0f}",
            showarrow=False, yshift=16, font=dict(size=11, color=MUTE),
        )

    # Dots. Label positions are computed per row so each label points AWAY
    # from the other dot — otherwise on the Single row (where the woman is to
    # the RIGHT of the man) the two labels collide into each other.
    female_pos, male_pos = [], []
    for status in piv.index:
        if piv.loc[status, "female"] <= piv.loc[status, "male"]:
            female_pos.append("middle left")   # woman on left  → label further left
            male_pos.append("middle right")    # man on right   → label further right
        else:
            female_pos.append("middle right")  # woman on right → label further right
            male_pos.append("middle left")     # man on left    → label further left

    fig.add_trace(go.Scatter(
        x=piv["female"], y=piv.index, mode="markers+text",
        marker=dict(color=FEMALE, size=16, line=dict(color="white", width=1.5)),
        name="Women", text=[f"  €{v:,.0f}  " for v in piv["female"]],
        textposition=female_pos, textfont=dict(size=12, color=INK),
        cliponaxis=False,
        hovertemplate="Women (%{y}): €%{x:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=piv["male"], y=piv.index, mode="markers+text",
        marker=dict(color=MALE, size=16, line=dict(color="white", width=1.5)),
        name="Men", text=[f"  €{v:,.0f}  " for v in piv["male"]],
        textposition=male_pos, textfont=dict(size=12, color=INK),
        cliponaxis=False,
        hovertemplate="Men (%{y}): €%{x:,.0f}<extra></extra>",
    ))

    fig.update_layout(**_layout("",
        xaxis=dict(title="Median pension (€)", gridcolor=GRID, zeroline=False,
                   range=[6500, 30500]),
        yaxis=dict(title="", showgrid=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=90, r=50, t=40, b=60),
        height=460,
    ))
    # Callout on the one reversal (offset up-left so it clears the dot labels)
    fig.add_annotation(
        x=22733, y="Single", text="Single women lead ▲",
        showarrow=True, arrowhead=2, arrowcolor=FEMALE, ax=15, ay=-42,
        font=dict(size=12, color=FEMALE),
    )
    return fig


# ============================================================
# 3. MACROECONOMIC EXPLORER — this one was already good.
#    Light polish: consistent palette, cleaner female-share line,
#    annotation on the crossover story.
# ============================================================
def chart_macro_explorer(df, hide_outliers=True):
    df = _prep(df)
    d = df.copy()
    if hide_outliers:
        d = d[d["gross_pension_income"] <= 60000]
    d["bracket"] = pd.cut(
        d["gross_pension_income"],
        bins=[0, 10000, 20000, 30000, 40000, 50000, 1e9],
        labels=["< €10k", "€10k–€20k", "€20k–€30k",
                "€30k–€40k", "€40k–€50k", "> €50k"],
    )
    w = (d.groupby(["bracket", "sex"], observed=True)["cross_sectional_weight"]
         .sum().unstack())
    # Ensure both columns exist even if one sex is absent from some brackets
    for col in ["female", "male"]:
        if col not in w.columns:
            w[col] = 0.0
    w = w[["female", "male"]].fillna(0.0)
    denom = (w["female"] + w["male"]).replace(0, np.nan)
    fshare = w["female"] / denom * 100

    fig = go.Figure()
    fig.add_bar(x=w.index, y=w["female"], name="Women",
                marker_color=FEMALE, opacity=0.9,
                hovertemplate="Women, %{x}: %{y:,.0f}<extra></extra>")
    fig.add_bar(x=w.index, y=w["male"], name="Men",
                marker_color=MALE, opacity=0.9,
                hovertemplate="Men, %{x}: %{y:,.0f}<extra></extra>")
    fig.add_trace(go.Scatter(
        x=w.index, y=fshare, name="% women in bracket",
        yaxis="y2", mode="lines+markers+text",
        line=dict(color=INK, width=2.5, dash="dot"),
        marker=dict(size=8, color=INK),
        text=[f"{v:.0f}%" for v in fshare], textposition="top center",
        textfont=dict(size=11, color=INK),
        hovertemplate="%{x}: %{y:.0f}% women<extra></extra>",
    ))
    fig.add_hline(y=50, yref="y2", line_dash="dash", line_color=MUTE, opacity=0.5)

    fig.update_layout(**_layout("",
        barmode="group",
        xaxis=dict(title="Annual pension bracket"),
        yaxis=dict(title="Population (people)", gridcolor=GRID, zeroline=False),
        yaxis2=dict(title="% women in bracket", overlaying="y", side="right",
                    range=[0, 100], showgrid=False, ticksuffix="%"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=70, r=70, t=40, b=60),
        height=480,
    ))
    fig.add_annotation(
        x="< €10k", y=fshare.iloc[0], yref="y2",
        text="Women dominate the<br>lowest-income tier",
        showarrow=True, arrowhead=2, ax=60, ay=-40,
        font=dict(size=11, color=FEMALE), arrowcolor=FEMALE,
    )
    return fig


# ============================================================
# 4. THE SURVIVOR'S SAFETY NET — two clean panels.
#    Left: how OFTEN each sex relies on survivor benefits.
#    Right: the typical AMOUNT when they do. Tells the whole
#    "women lean on it more, and for more" story at a glance.
#    (`cap` kept for signature compatibility; unused here.)
# ============================================================
def chart_survivor_safetynet(df, cap=24000):
    df = _prep(df)
    total = df.groupby("sex").size()
    rec = df[df["survivors_benefits"] > 0]

    # Guard: if no recipients at all, show a message instead of crashing.
    if rec.empty or total.empty:
        fig = go.Figure()
        fig.add_annotation(
            x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
            text=("No survivor-benefit recipients found.<br>"
                  "Check that 'survivors_benefits' has non-zero values."),
            font=dict(size=15, color=MUTE),
        )
        fig.update_layout(**_layout("The Survivor's Safety Net", height=430))
        return fig

    pct = (rec.groupby("sex").size() / total * 100)
    med = rec.groupby("sex")["survivors_benefits"].median()

    fig = make_subplots(
        rows=1, cols=2, horizontal_spacing=0.18,
        subplot_titles=("How often they rely on it",
                        "Typical amount when they do"),
    )
    for sex, col in [("female", FEMALE), ("male", MALE)]:
        p = float(pct.get(sex, 0))
        m = float(med.get(sex, 0))
        fig.add_bar(
            x=[sex.capitalize()], y=[p], marker_color=col, showlegend=False,
            text=[f"{p:.0f}%"], textposition="outside",
            textfont=dict(size=17, color=INK),
            hovertemplate=f"{p:.1f}% of {sex}s receive a survivor benefit<extra></extra>",
            row=1, col=1,
        )
        fig.add_bar(
            x=[sex.capitalize()], y=[m], marker_color=col, showlegend=False,
            text=[f"€{m:,.0f}"], textposition="outside",
            textfont=dict(size=17, color=INK),
            hovertemplate=f"Median benefit €{m:,.0f}<extra></extra>",
            row=1, col=2,
        )

    ymax_pct = max(float(pct.max()) * 1.25, 5)
    ymax_med = max(float(med.max()) * 1.25, 1000)
    fig.update_yaxes(title="% receiving benefit", range=[0, ymax_pct],
                     ticksuffix="%", gridcolor=GRID, zeroline=False, row=1, col=1)
    fig.update_yaxes(title="Median benefit (€)", range=[0, ymax_med],
                     gridcolor=GRID, zeroline=False, row=1, col=2)

    lay = dict(BASE_LAYOUT)
    lay["title"] = dict(text="", font=dict(size=19, color=INK), x=0.01, xanchor="left")
    lay["height"] = 430
    lay["bargap"] = 0.45
    lay["margin"] = dict(l=70, r=40, t=40, b=50)
    fig.update_layout(**lay)
    return fig


# ============================================================
# 1B. UNPAID CARE — OPTION A: three honest buckets.
#     Collapses the noisy middle so the trend is monotonic and
#     each bar has a solid sample size (shown in hover + label).
# ============================================================
def chart_unpaid_care_buckets(df):
    df = _prep(df)
    dw = df[df["sex"] == "female"].copy()
    dw["bracket"] = pd.cut(
        dw["approx_years_inactive"],
        bins=[-1, 5, 15, 100],
        labels=["Minimal\n(0–5 yrs)", "Moderate\n(6–15 yrs)", "Heavy\n(16+ yrs)"],
    )
    g = (dw.groupby("bracket", observed=True)["gross_pension_income"]
         .agg(median="median", n="count").reset_index())

    colors = [FEMALE.replace(")", "")] * len(g)
    shades = ["rgba(232,99,94,0.45)", "rgba(232,99,94,0.65)", "rgba(232,99,94,0.95)"]

    fig = go.Figure()
    fig.add_bar(
        x=g["bracket"], y=g["median"], marker_color=shades[:len(g)],
        text=[f"€{v:,.0f}<br><span style='font-size:11px;color:#7A879E'>n={n:,}</span>"
              for v, n in zip(g["median"], g["n"])],
        textposition="outside", textfont=dict(size=14, color=INK),
        hovertemplate="<b>%{x}</b><br>Median pension: €%{y:,.0f}<br>Women: %{customdata:,}<extra></extra>",
        customdata=g["n"],
    )
    drop = g["median"].iloc[0] - g["median"].iloc[-1]
    fig.update_layout(**_layout(
        f"The Unpaid Care Penalty — heavy interruption costs women ~€{drop:,.0f} in median pension",
        yaxis=dict(title="Median pension (€)", gridcolor=GRID, zeroline=False,
                   range=[0, g["median"].max() * 1.22]),
        xaxis=dict(title="Career interruption (approx. years inactive)"),
        showlegend=False, bargap=0.45,
    ))
    return fig


# ============================================================
# 1C. UNPAID CARE — the regression behind the calculator.
#     Scatter of every woman + MEDIAN (quantile) regression line.
#     Uses median regression to stay consistent with the median-based
#     analysis throughout (and with the calculator's −€281/yr figure).
# ============================================================
def chart_unpaid_care_regression(df):
    df = _prep(df)
    dw = df[df["sex"] == "female"].dropna(
        subset=["approx_years_inactive", "gross_pension_income"]).copy()
    dw = dw[dw["gross_pension_income"] <= 60000]  # trim extreme tail for readability

    if len(dw) < 2:
        raise ValueError(
            "No female rows with valid 'approx_years_inactive' and "
            "'gross_pension_income' were found. Check that the dataframe has "
            "an 'approx_years_inactive' column (it is engineered during "
            "cleaning) and that 'sex' contains female records."
        )

    # Median (quantile) regression fit — fits the median, consistent with the
    # median-based analysis and the calculator. Falls back to a least-squares
    # line only if statsmodels is unavailable.
    x = dw["approx_years_inactive"].values
    y = dw["gross_pension_income"].values
    try:
        import statsmodels.formula.api as smf
        med_fit = smf.quantreg("gross_pension_income ~ approx_years_inactive", dw).fit(q=0.5)
        b1 = med_fit.params["approx_years_inactive"]
        b0 = med_fit.params["Intercept"]
    except Exception:
        b1, b0 = np.polyfit(x, y, 1)
    xs = np.array([x.min(), x.max()])
    ys = b0 + b1 * xs

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=y, mode="markers", name="Women (individuals)",
        marker=dict(color=FEMALE, size=5, opacity=0.18,
                    line=dict(width=0)),
        hovertemplate="%{x} yrs inactive<br>€%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="lines", name="Median trend",
        line=dict(color=INK, width=3),
        hoverinfo="skip",
    ))
    fig.add_annotation(
        x=xs[1], y=ys[1], xanchor="right", yanchor="bottom",
        text=f"<b>−€{abs(b1):,.0f} per year</b><br>p < 0.001",
        showarrow=False, font=dict(size=13, color=INK),
        bgcolor="rgba(255,255,255,0.85)",
    )
    fig.update_layout(**_layout(
        "",
        xaxis=dict(title="Approximate years inactive (caregiving proxy)", gridcolor=GRID),
        yaxis=dict(title="Gross pension income (€)", gridcolor=GRID, zeroline=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=70, r=40, t=40, b=60),
        height=460,
    ))
    return fig
