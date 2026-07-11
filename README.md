# 📊 Gender Pension Gap: Structural Inequality Simulator

An interactive, data-driven web application built with Streamlit to visualize, quantify, and project the compounding effects of structural demographic inequalities on retirement income in Spain.

---

## 📖 Project Overview
State pensions across Europe are increasingly strained. Reliance on systemic retirement structures often leaves specific demographics — particularly women, caregivers, and those with lower educational attainment — highly exposed to inflation and poverty risks.

This project bridges the gap between macroeconomic data and personal financial literacy. By analysing national retiree data, it isolates the financial penalties of unpaid caregiving and educational gaps, and translates those systemic trends into a personalised, interactive predictive calculator.

**Headline finding:** the weighted median pension for women is roughly **45% lower** than for men (≈ €12,400 vs €22,600).

---

## 🗂️ Project Structure

The analysis is organised as a reproducible pipeline — each notebook has one job and feeds the next.

```
predictive-modeling-wealth-gap/
│
├── notebooks/
│   ├── 01_data_discovery.ipynb      # explore raw ECV files, decide what to keep & why
│   ├── 02_data_cleaning.ipynb       # raw → clean CSV (feature engineering, validation)
│   ├── 03_data_processing.ipynb     # statistical tests (gap, ANOVA, regression)
│   └── 04_eda.ipynb                 # visual exploration & narrative
│
├── streamlit-app/
│   ├── app.py                       # the 3-tab dashboard & calculator
│   ├── pension_charts.py            # reusable Plotly chart functions
│   ├── clean_retirees_spain.csv     # cleaned dataset (output of notebook 02)
│   └── data_dictionary.json         # code → readable-name mapping (output of 02)
│
├── data/
│   └── raw/datos_2025/              # raw ECV 2025 microdata (not committed)
│
└── README.md
```

**Pipeline flow:** `01 discovery → 02 cleaning → 03 statistics → 04 EDA → Streamlit app`

- **Discovery** documents *why* the key data decisions were made (retiree definition, target leakage).
- **Cleaning** *executes* those decisions and exports the modelling-ready dataset.
- **Processing** runs the statistical tests that power every headline number.
- **EDA** and the **app** consume the clean data for storytelling.

---

## 🗄️ Data

The dataset derives from the Spanish **ECV 2025** (Encuesta de Condiciones de Vida / EU-SILC), the national living-conditions survey. The raw data ships as four linked files (personal, register, household-basic, household); this project joins them into one person-level cohort of **9,669 retirees**, representing ~6.2 million people once survey weights are applied.

* **Target variable:** `gross_pension_income` (raw code `PY100G`)
* **Key features:** `sex`, `marital_status`, `education`, `approx_years_inactive` (caregiving proxy), `survivors_benefits`, `life_satisfaction`
* **Survey weights:** `cross_sectional_weight` (`PB040`) — used for all population-level figures
* **Retiree definition:** anchored on actually drawing a pension (`PY100G > 0`), **not** self-identified status, which is polluted by €0/missing records
* **Data dictionary:** the full code → readable-name mapping is exported as `data_dictionary.json` alongside the clean CSV

> *Source note: ECV 2025 microdata, Instituto Nacional de Estadística (INE).*

---

## 🧹 Cleaning & Preprocessing
Key data-engineering steps (see `02_data_cleaning.ipynb`):

* **Retiree filtering & file merge:** joined the personal and register files on person ID; filtered to true pension recipients.
* **Missing data:** dropped columns >15% missing; dropped rows null only in the target variable, to preserve volume without biasing the regression.
* **Feature engineering:** derived `age` and `approx_years_inactive` (a caregiving proxy ≈ `age − years_worked − 16`); binned pension into `income_bucket` tiers and life satisfaction into low/medium/high.
* **Education merge:** combined two small vocational codes (n=690 + n=29) into one tier — documented in-notebook.
* **Standardisation:** consistent lowercase categorical labels for programmatic stability.
* **Validation & guard-rails:** assertions on the final export (no null pensions, `sex ∈ {male, female}`, unique IDs) catch data-format drift before it reaches the app.

### A note on data validation
Survivor-benefit consistency was checked directly. Over **all rows** the hierarchy (survivor benefit ≤ gross pension) holds ~95.5% of the time — but this is inflated by the ~88% of retirees who receive **zero** survivor benefit. Among **actual recipients**, consistency is ~61%. The anomalies (benefit > gross pension) are **retained**, not deleted: they trace to lump-sum arrears and separate civil-servant pension regimes.

---

## 🔍 Exploratory Data Analysis (EDA)
The EDA visualises the structural gaps with **Plotly** (see `04_eda.ipynb` and `pension_charts.py`):

1. **The Education Premium** — median pension by education level shows a ~2.6× spread between university and primary education.
2. **The Unpaid Care Penalty** — a regression scatter of every woman (years inactive vs. pension) with a fitted median-trend line makes the per-year penalty visible.
3. **The Marital Divergence** — a dumbbell chart per marital status shows the male–female gap as line length, revealing the *substitution effect*: single women out-earn single men, but every married-track status flips.
4. **The Survivor's Safety Net** — a two-panel chart shows women rely on survivor benefits far more often (≈23% vs 3%) and at higher amounts.

*(Design choices: medians are used throughout because pension income is right-skewed, and one consistent colour meaning — coral = women, navy = pension amounts — is applied across the whole app.)*

---

## 🔬 Methodology & Statistical Rigor
The predictive engine is grounded in empirical analysis, and — because the sample is large (~9,700 rows) — every test reports an **effect size**, not just a p-value (with that many rows almost anything is "significant"; the effect size is what shows it's *meaningful*).

* **The Gender Gap (Mann–Whitney U):** a non-parametric test (correct for skewed data) confirms the male–female gap is highly significant (p < 0.001), with a medium effect size (rank-biserial ≈ −0.35).

* **The Caregiving Penalty (Median / Quantile Regression):** the caregiving penalty is estimated with **median (quantile) regression** — chosen to stay consistent with the median-based analysis throughout and to be robust to the right-skewed pension distribution. Each additional year out of the workforce is associated with about **−€281** in annual pension for the typical woman (p < 0.001). **OLS is reported as a robustness check** (−€375/yr with robust HC3 standard errors); both methods agree in direction and significance, so the finding is method-independent. Spearman's ρ ≈ **−0.48** confirms a strong negative association.
  > *Caveat: `approx_years_inactive` is a proxy for time out of paid work — it cannot separate caregiving from late entry or early retirement. The coefficient is an **association, not proof of causation**.*

* **The Education Premium (ANOVA + Tukey HSD):** a one-way ANOVA confirms education significantly drives pension (F ≈ 608, p < 0.001) with a **large** effect size (η² ≈ 0.24). A **Tukey HSD post-hoc** test then identifies *which* levels differ — every pair is significant. Anchored to secondary education, the data shows a **+60.5% premium** for university graduates and a **−38.8% penalty** for primary education or below.

---

## 🖥️ The Application
A three-tab Streamlit dashboard:

1. **Exploratory Analysis** — the four EDA charts with the systemic findings.
2. **Financial Literacy Calculator** — a personalised projection: pick a demographic profile and see the base pension, education impact, and caregiving penalty combine into a projected pension, with a waterfall breakdown and an inflation-adjusted 20-year purchasing-power chart.
3. **Wealth Strategy** — translates the personal shortfall into an educational compound-growth projection (invest the gap monthly to age 65), mapped to a risk-profile ETF.

*The calculator's caregiving penalty (−€281/yr) is taken directly from the median-regression coefficient, so the app and the statistics stay consistent.*

---

## 💻 Tech Stack
* **Language:** Python 3.x
* **Data manipulation:** Pandas, NumPy
* **Statistical modelling:** SciPy (ANOVA, Mann–Whitney), Statsmodels (quantile & OLS regression, Tukey HSD)
* **Visualisation:** Plotly (Graph Objects & Express)
* **Web framework:** Streamlit

---

## ⚠️ Limitations
* **Caregiving is a proxy.** `approx_years_inactive` captures all time out of paid work, not caregiving specifically — so the penalty is an association, not a causal effect.
* **Cross-sectional data.** The survey is a single-year snapshot; it cannot track individuals over time.
* **Illustrative investment returns.** The Wealth Strategy tab uses assumed long-run returns (7/5/3%) for education only — it is explicitly **not** financial advice.
* **Regional aggregation.** Figures are national; regional pension systems may differ.

---

## 🚀 How to Run Locally

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/pension-gap-simulator.git
   cd pension-gap-simulator
   ```

2. **Create a virtual environment & install dependencies**
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
   *(If there's no `requirements.txt`: `pip install streamlit pandas numpy plotly scipy statsmodels`.)*

3. **Run the app** (from inside the app folder)
   ```bash
   cd streamlit-app
   streamlit run app.py
   ```

4. **(Optional) Reproduce the analysis** — run the notebooks in order (`01 → 02 → 03 → 04`) with *Restart & Run All*. Notebook 02 regenerates `clean_retirees_spain.csv`.

---

## 🎤 Presentation & Demo
* **Live Application:** (https://helenakrenzlin-spains-gender-gap-analys-streamlit-appapp-hogqbu.streamlit.app/)
* **Presentation Deck:** (https://docs.google.com/presentation/d/1bahE40dfsVD5LnWryiL-LriVq5InOdUfjYqoLPVpjic/edit?slide=id.p1#slide=id.p1)

---

## 👤 Author
Helena Krenzlin Martinez— Ironhack Data Analytics Bootcamp capstone.
