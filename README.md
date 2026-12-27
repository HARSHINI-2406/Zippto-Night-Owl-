# Zippto Night Owl – Late-Night Delivery Profitability Analysis

**Report** : https://drive.google.com/drive/folders/1wYDGLlrphW-RlP62UVJvZvQjgsoTYfcv?usp=sharing 

**Live Dashboard** : https://4qqhb7zph8bqtdvvsmupz2.streamlit.app/

**India AI Open Hackathon | Round 2**

An end-to-end data analytics project investigating whether Zippto's late-night food delivery operations (12 AM–4 AM) generate profit or losses across four major cities.

## Project Overview

Late-night delivery demand can increase order volume, but additional rider expenses, discounts, packaging costs, and fixed store operating costs may reduce profitability.

This project analyzes 16 weeks of order data to evaluate late-night business performance, identify profitable and loss-making cities, and measure the impact of a free-delivery experiment.

**Key objective:** Determine whether Zippto should continue, optimize, or expand its late-night delivery operations.

## Business Problem

Zippto wants to understand:

- Are late-night orders profitable after accounting for all operating costs?
- Which cities and hourly periods perform best?
- Does free delivery increase customer orders and conversion?
- Does increased order frequency translate into higher contribution margin?
- What operational changes should the business prioritize?

## Dataset

The analysis uses approximately 340,000 raw order records covering 16 weeks.

The dataset includes:
- Order transactions
- Customer information
- Experiment assignments
- Rider information
- Store details
- Rider costs by hour
- Fixed operating cost information

Data preparation includes duplicate removal, city-name standardization, UTC-to-IST conversion, test-order exclusion, refund handling, and order-status validation.

## Key Findings

- **29,343** late-night orders were identified.
- Late-night orders represented approximately **16.89%** of launch-period delivered orders.
- Night average order value was approximately **₹475.08**, compared with **₹575.30** during the day.
- Night contribution margin was approximately **−₹21.52 per order**, after allocating fixed night-store costs.
- Daytime contribution margin was approximately **₹97.17 per order**.
- Hyderabad and Gurugram showed the weakest late-night contribution margins among the four cities.
- The free-delivery experiment increased night orders per assigned customer by approximately **14.85%**, but reduced contribution margin per assigned customer by approximately **₹14.25**.

These findings indicate that higher order volume does not necessarily mean higher profitability.

## Methodology

1. **Data Cleaning:** Removed duplicate records, standardized city labels, converted timestamps to Indian Standard Time, and separated refunds, cancellations, and test orders.
2. **Exploratory Analysis:** Examined order patterns, customer behavior, city performance, and hourly trends.
3. **Unit Economics:** Calculated revenue, rider costs, packaging costs, and fixed store costs, including store-nights with zero orders.
4. **Experiment Evaluation:** Compared free-delivery and control groups using conversion, order frequency, AOV, contribution margin, statistical tests, and confidence intervals.
5. **Business Recommendations:** Developed operational recommendations based on profitability and experiment outcomes.

## Technology Stack

- **Python:** Data cleaning, analysis, and statistical evaluation
- **Pandas & NumPy:** Data manipulation and calculations
- **SQL:** Business queries and analytical insights
- **Plotly:** Interactive visualizations
- **Streamlit:** Interactive dashboard
- **Jupyter Notebook:** Exploratory analysis

## Interactive Dashboard

The Streamlit dashboard provides:

- City-wise performance analysis
- Hourly and weekly order trends
- Experiment group comparisons
- Contribution margin analysis
- KPI summaries
- Order-level drill-down
- Interactive filters

## Project Structure

```text
Zippto-Night-Owl/
│
├── requirements.txt
├── README.md
│
└── zippto-night-owl/
    ├── dashboard/
    │   └── app.py
    ├── data/
    │   ├── raw/
    │   └── processed/
    ├── notebooks/
    │   └── night_owl_analysis.ipynb
    ├── outputs/
    ├── reports/
    │   ├── final_report.pdf
    │   └── cfo_memo.pdf
    ├── sql/
    │   └── analysis_queries.sql
    ├── src/
    │   └── run_analysis.py
    ├── questions.md
    └── requirements.txt
```

## Run Locally

Clone the repository:

```bash
git clone https://github.com/HARSHINI-2406/Zippto-Night-Owl-.git
cd Zippto-Night-Owl-
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Launch the dashboard:

```bash
streamlit run zippto-night-owl/dashboard/app.py
```

## Deployment

The interactive dashboard is built using Streamlit and can be deployed through Streamlit Community Cloud.

**Main file path:**

```text
zippto-night-owl/dashboard/app.py
```

## Reports and Deliverables

- `reports/final_report.pdf` – Detailed analytical report
- `reports/cfo_memo.pdf` – One-page executive recommendation
- `sql/analysis_queries.sql` – SQL queries for business questions
- `outputs/` – Processed analytical results and experiment findings
- `notebooks/night_owl_analysis.ipynb` – Analysis notebook

## Business Recommendation

The analysis suggests that Zippto should avoid expanding late-night operations based solely on order growth.

Instead, the business should optimize late-night operations city by city, review rider and store costs, and evaluate delivery incentives based on contribution margin rather than order volume alone.

## Conclusion

The Zippto Night Owl project demonstrates how data analytics, SQL, statistical testing, and interactive dashboards can support business decisions by connecting customer behavior with operational costs and profitability.

**Repository:** https://github.com/HARSHINI-2406/Zippto-Night-Owl-
