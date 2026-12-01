# Egypt Retail Executive BI Dashboard

Interactive Streamlit + Plotly dashboard for Egypt retail sales (Jan 2025 – Jun 2026), built for BIDM Assignment 3.

**Live app:** https://mernamohamed.streamlit.app/

![Dashboard screenshot](screenshot.png)

## Features
- 4 sidebar filters: Branch, Category, Channel, Period (with empty-selection warning)
- 5 KPI cards with YoY change and targets
- 4 Plotly charts: ranked category bar, dual-axis monthly trend, marketing spend scatter with OLS trendline, branch > category > channel sunburst
- Branch scorecard with progress bars and 6-month sparklines
- Automated alert / insight messages
- Download button for the filtered data (CSV)

## Dataset
`data/egypt_retail_sales.csv` – 900 rows: Date, Branch, Category, Channel, Revenue_EGP, Profit_EGP, Marketing_Spend_EGP, Orders, Rating.

## Run locally
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Key insights
- Beauty & Care (~42%) and Fashion (~36%) have the highest margins, while Electronics and Groceries bring the most volume at low margin.
- H1 2026 revenue is about 14.6% above H1 2025, and online share keeps rising.
- Marketing spend and revenue are strongly related (R² around 0.8 on the trendline).
- Giza Electronics rating fell to about 3.6 in 2026 and margin dropped with it.

## Recommendations
1. Shift more marketing budget toward Beauty & Care and Fashion, where each EGP of revenue returns the most profit.
2. Audit fulfillment and warranty handling for Giza Electronics before the next campaign.
3. Keep growing the online channel, especially in the fastest growing branches, and review in-store promotions to match.

## Project structure
```
app.py
requirements.txt
.streamlit/config.toml
data/egypt_retail_sales.csv
.gitignore
README.md
```
