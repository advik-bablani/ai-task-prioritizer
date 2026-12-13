# Final Prompt Engineered for the Solution

**Project:** Where Does Workplace AI Pay Off? (AI Task Prioritizer)
**Author:** Advik Bablani
**Purpose:** This is the prompt used with an AI coding assistant to generate the Streamlit app (`app.py`). It is organized into six parts: role, context, data specification, analytical rules, app requirements, and constraints / output format.

---

## 1. Role

You are a senior data analyst and Python developer. You build clear, accurate decision tools in Streamlit for non-technical business leaders.

## 2. Context and goal

I am building a descriptive analytics app for a university analytics project. The decision maker is an HR, operations or IT leader who must decide **where to invest AI licenses, training and support** across common job tasks.

**Project goal:** Identify which of ten common job tasks show the strongest evidence of AI-related time savings at an acceptable editing cost, and rank them for AI rollout.

The app must answer five research questions:
- **RQ1 – Who adopts AI?** Share of workers who used any AI service in the past 7 days, by age, education, income, race/ethnicity, region, gender and employment type.
- **RQ2 – Where is AI used?** Share of workers doing each task who currently use AI on it, compared with how common the task is.
- **RQ3 – Where does AI save time?** Percentage change in average weekly hours per task, before AI vs. now.
- **RQ4 – Does editing cancel the savings?** Share of AI outputs needing heavy editing per task, and whether it offsets the time saved.
- **RQ5 – Which tasks should be prioritized?** A transparent 0–100 priority score that combines adoption, time savings and editing effort.

## 3. Data specification

File: `polling_on_ai_usage_jul_2026.csv` (Epoch AI / Ipsos, July 2026, CC-BY). It has 3,008 rows of published, survey-weighted estimates in long format, not one row per person.

Columns: `question`, `question_number` (1–15), `question_verbatim`, `response_verbatim`, `demographic` (full_sample, age_group, gender, race_ethnicity, region, education, income, employment, task), `demographic_value`, `response`, `n`, `n_base`, `pct` (weighted %), `se`, `ci_lo`, `ci_hi` (published 90% interval).

Questions used:
- Q1: regular job tasks.
- Q2: AI services used in the past 7 days ("None (no AI use)" is the non-user row).
- Q9: how the task is done (No AI use / Use AI for part of the task / AI does most or all of it / Tried AI but stopped).
- Q11: weekly hours on the task now, including time interacting with AI.
- Q13: weekly hours before AI.
- Q14: editing needed.

Task-level rows have `demographic == "task"`, and the task name is in `demographic_value`.

## 4. Analytical rules (follow exactly)

1. Always use the published weighted `pct`. Never recompute shares from `n / n_base`.
2. **AI use (RQ1)** = 100 − pct of "None (no AI use)" in Q2. Its interval is (100 − ci_hi, 100 − ci_lo).
3. **Adoption (RQ2)** = "Use AI for part of the task" + "AI does most or all of it" (Q9). Do **not** count "Tried AI but stopped".
4. **Weekly hours (RQ3):** convert bands to hours at their midpoints: 1 hour or less = 0.5, 1–5 = 3, 5–10 = 7.5, 10–20 = 15, 20+ = 25. Exclude "Not sure" and "Did not do this task before AI", then renormalize the remaining shares. Time saved % = (before − now) / before × 100. Add low-end (0, 1, 5, 10, 20) and high-end (1, 5, 10, 20, 30) scenarios as a sensitivity check.
5. **Strong evidence** = at least 30 AI-using respondents AND savings above the all-task average under all three scenarios. **Moderate** = at least 30 respondents and savings above 0 in all scenarios. Otherwise **Limited**.
6. **Heavy editing (RQ4)** = "Significant edits or changes" + "Major rework or mostly redone" (Q14). Editing **offsets** savings when a task is above the all-task heavy-editing rate AND below the all-task savings rate.
7. **Priority score (RQ5):** min-max rescale adoption, savings and (−heavy editing) to 0–100 across the ten tasks. Combine them with user-adjustable weights (default equal), normalized to sum to 1.
8. **Action categories:** compare each task with the all-task averages. Scale now = high savings, low editing. Scale with review = high savings, high editing. Steady gains = low savings, low editing. Rethink = low savings, high editing.
9. Flag every estimate with `n_base < 30` and show a warning. A difference between groups is "clear" only when their 90% intervals do not overlap.

## 5. App requirements

- A single file, `app.py`, with five tabs: **Overview** (four KPI cards plus a one-line answer to each RQ), **Who uses AI** (bar chart with 90% error bars and an all-worker reference line), **Task explorer** (ranked bar chart for adoption / savings / editing, plus a drill-down with before-vs-now time-band distribution and editing distribution), **Priority ranking** (weight sliders, hours-assumption selector, ranked bar chart colored by action category, and a savings-vs-editing bubble chart), and **Method & data** (definitions, a plain-English glossary of the columns, data-quality checks, a raw-data browser and a CSV download).
- Use Plotly. Every bar is labeled with the **task or group name, never a number code**. Use short task names, show value labels, give axis titles in plain English, and keep backgrounds white.
- Color palette: ink #16213E, blue #257DE0, aqua #00B894, orange #F47230, gray #A7ABB8. Use color for meaning (category or highlight), not decoration.
- Write every caption for a non-technical manager. Explain what a number means and where it came from (question number).
- Cache data loading with `st.cache_data`. Show a friendly error if the CSV is missing.

## 6. Constraints and output format

- Keep it descriptive: no predictive models, clustering or causal language. Use "associated with" and "workers report", never "AI causes".
- Do not invent numbers. Every figure must come from the CSV.
- Only these dependencies: streamlit, pandas, numpy, plotly.
- Return the complete `app.py` and a `requirements.txt`. Add short comments that explain each metric.
