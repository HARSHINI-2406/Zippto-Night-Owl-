# Zippto Night Owl — Data Analyst (Gen AI)

**Decision headline:** Night orders are demand-positive but contribution-margin negative after full night store costs.

## Project contents
- `data/raw/zippto_night_owl_v1.1.zip` — original source data.
- `data/processed/raw_orders_for_audit.csv.gz` and `deduplicated_orders.csv.gz` — raw/deduplicated audit tables for Q10–Q11.\n- `data/processed/cleaned_delivered_orders.csv.gz` — cleaned delivered orders across all 16 weeks.
- `data/processed/launch_delivered_orders.csv.gz` — cleaned delivered orders since launch.
- `outputs/` — answer table, data-quality log, experiment readout, weekly novelty and city/hour economics.
- `sql/analysis_queries.sql` — SQL for the 12 business questions.
- `src/run_analysis.py` — reproducible data cleaning and analysis pipeline.
- `dashboard/app.py` — interactive Streamlit dashboard.
- `reports/final_report.pdf` and `reports/cfo_memo.pdf` — report and one-page decision memo.

## Headline results
- Clean delivered orders: **316,981**
- Night order share since launch: **16.89%**
- Night contribution margin/order: **₹-21.52**
- Day contribution margin/order: **₹97.17**
- Night repeat rate: **85.72%**
- Free-delivery night orders/assigned user: **0.7467** vs control **0.6501** (+14.85%)

## Reproduce locally
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python src/run_analysis.py
streamlit run dashboard/app.py
```

## Deploy the dashboard (Streamlit Community Cloud)
1. Create a **public** GitHub repository and upload the contents of this folder (not the outer ZIP).
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Select the repository, branch `main`, and main file path `dashboard/app.py`.
4. Click Deploy. The app reads the committed compressed CSV from `data/processed/`.
5. Copy the public `streamlit.app` URL into the hackathon submission form.

## SQL
The SQL tables map to these files: `cleaned_delivered_orders` → `cleaned_delivered_orders.csv.gz`; `launch_orders` → `launch_delivered_orders.csv.gz`; `raw_orders` → `raw_orders_for_audit.csv.gz`; `deduplicated_orders` → `deduplicated_orders.csv.gz`; plus `experiment_assignment.csv`, `stores.csv`, `store_nights.csv`, and `cost_rider_by_hour.csv`. The output CSVs include the exact results; `sql/analysis_queries.sql` contains the answer queries and notes. For SQLite, import the CSVs using DB Browser for SQLite or Python's `pandas.to_sql`.

## Metric definitions
- Night = IST hour 00:00–03:59; Day = all other hours.
- Launch = 28 Sep 2026 00:00 IST onwards.
- Net revenue = 22% × (GMV − discount) + delivery fee.
- Contribution = net revenue − rider cost by hour − ₹7 packaging − allocated night store costs.
- Night fixed store cost = ₹2,300 per night-enabled store-night; all 16 enabled stores are charged for each date in the launch period, including store-nights with no orders. Total fixed night cost = ₹2,060,800 over 56 nights.
- Refund rate = absolute refunded GMV / gross GMV. Refund rows are linked using base order_id after removing `-R`.

## AI judgment
AI helped draft code and report structure. All calculations were independently executed with Pandas and checked against the stated SQL definitions. A timestamp interpretation error was caught and corrected: Z-stamped UTC rows must be converted to IST before assigning the night/day label.

## Important interpretation note
The contribution margin uses the supplied fixed-cost rule across all night-enabled store-nights, including empty store-nights. The dashboard recalculates the fixed-cost pool for the selected city/week scope and applies it before the experiment-group filter so the group comparison shares the same cost allocation basis.
