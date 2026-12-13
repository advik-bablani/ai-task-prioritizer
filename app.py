"""
Where Does Workplace AI Pay Off?  —  AI Task Prioritizer
Descriptive analytics app (Streamlit) built on the Epoch AI / Ipsos
"Polling on AI usage" survey of 1,103 employed US adults, July 2026 (CC-BY).

Author: Advik Bablani
Run locally:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------------
# Page setup and visual style
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Where Does Workplace AI Pay Off?", page_icon="📊", layout="wide")

INK = "#16213E"        # headings and text
MUTED = "#5B6175"      # secondary text
GRID = "#E6E3DC"
BLUE = "#257DE0"       # primary series
ORANGE = "#F47230"     # contrast series / warning emphasis
AQUA = "#00B894"       # positive
GRAY = "#A7ABB8"       # de-emphasised
FONT = "Inter, Segoe UI, Helvetica, Arial, sans-serif"

QUAD_COLORS = {"Scale now": AQUA, "Scale with review": BLUE, "Steady gains": GRAY, "Rethink": ORANGE}

st.markdown(
    """
    <style>
      .block-container {padding-top: 3.5rem; max-width: 1250px;}
      h1, h2, h3 {color: #16213E; letter-spacing: -0.01em;}
      .kpi {background:#FFFFFF; border:1px solid #E6E3DC; border-radius:14px; padding:18px 20px; height:100%;}
      .kpi .v {font-size:2.1rem; font-weight:700; color:#16213E; line-height:1.1;}
      .kpi .l {font-size:0.92rem; color:#5B6175; margin-top:6px;}
      .note {background:#F3F1EC; border-left:4px solid #257DE0; padding:12px 16px; border-radius:8px; color:#16213E;}
      .warn {background:#FFF4EC; border-left:4px solid #F47230; padding:12px 16px; border-radius:8px; color:#16213E;}
      .ans {background:#FFFFFF; border:1px solid #E6E3DC; border-radius:12px; padding:12px 16px; margin-bottom:8px;}
      .ans b {color:#257DE0;}
      .tag {display:inline-block; padding:2px 10px; border-radius:999px; font-size:0.8rem; font-weight:600; color:#16213E;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# Metric definitions (identical to the analysis used in the slide deck)
# ----------------------------------------------------------------------------
DATA_FILE = "polling_on_ai_usage_jul_2026.csv"
SMALL_BASE = 30

SCENARIOS = {
    "Midpoint of each band (main estimate)": {"1 hour or less": 0.5, "1–5 hours": 3, "5–10 hours": 7.5, "10–20 hours": 15, "20+ hours": 25},
    "Low end of each band": {"1 hour or less": 0.0, "1–5 hours": 1, "5–10 hours": 5, "10–20 hours": 10, "20+ hours": 20},
    "High end of each band": {"1 hour or less": 1.0, "1–5 hours": 5, "5–10 hours": 10, "10–20 hours": 20, "20+ hours": 30},
}
MAIN = "Midpoint of each band (main estimate)"
BANDS = list(SCENARIOS[MAIN].keys())

SHORT = {
    "Designing computer or information systems": "Designing IT systems",
    "Developing policies, systems, or processes": "Developing policies & processes",
    "Analyzing or evaluating data": "Analyzing data",
    "Preparing contracts, applications, or permits": "Preparing contracts & permits",
    "Reading documents to inform work": "Reading documents",
    "Explaining or providing info to clients": "Explaining info to clients",
    "Determining values or prices": "Determining values or prices",
    "Advising on business or operational matters": "Advising on business matters",
    "Assessing student capabilities or needs": "Assessing students",
    "Maintaining operational records": "Maintaining records",
}
DIMENSIONS = {
    "Age": "age_group", "Education": "education", "Household income": "income",
    "Race / ethnicity": "race_ethnicity", "Region": "region", "Gender": "gender", "Employment": "employment",
}
QUADRANTS = {(True, False): "Scale now", (True, True): "Scale with review",
             (False, False): "Steady gains", (False, True): "Rethink"}
LABEL_POS = {
    "Analyzing or evaluating data": "bottom center", "Preparing contracts, applications, or permits": "top left",
    "Assessing student capabilities or needs": "bottom center", "Developing policies, systems, or processes": "top left",
    "Designing computer or information systems": "top center", "Advising on business or operational matters": "top center",
    "Determining values or prices": "top center", "Explaining or providing info to clients": "top center",
    "Reading documents to inform work": "bottom center", "Maintaining operational records": "bottom center",
}
QUAD_MEANING = {
    "Scale now": "Above-average time savings and below-average heavy editing. Expand licenses and training first.",
    "Scale with review": "Above-average time savings, but heavy editing is common. Expand with review checklists and quality checks.",
    "Steady gains": "Below-average savings with light editing. Low-risk, modest gains; include in general rollout.",
    "Rethink": "Below-average savings and above-average heavy editing. Editing appears to eat into the benefit; investigate before investing.",
}


@st.cache_data
def load(path=DATA_FILE):
    d = pd.read_csv(path)
    d["small_base"] = d["n_base"] < SMALL_BASE
    return d


def mean_hours(rows, hours):
    """Weighted mean weekly hours from band shares. 'Not sure' and 'Did not do
    this task before AI' are excluded and the remaining shares renormalised."""
    r = rows[rows.response.isin(BANDS)]
    return float(np.sum(r.pct.values * r.response.map(hours).values) / r.pct.sum())


@st.cache_data
def task_table(d, scenario=MAIN, weights=(1 / 3, 1 / 3, 1 / 3)):
    hours = SCENARIOS[scenario]
    q1 = d[(d.question_number == 1) & (d.demographic == "full_sample")].set_index("response").pct
    tq = lambda q: d[(d.question_number == q) & (d.demographic == "task")]
    q9, q11, q13, q14 = tq(9), tq(11), tq(13), tq(14)
    rows = []
    for task, g9 in q9.groupby("demographic_value"):
        p9 = g9.set_index("response").pct
        g11, g13 = q11[q11.demographic_value == task], q13[q13.demographic_value == task]
        p14 = q14[q14.demographic_value == task].set_index("response").pct
        before, now = mean_hours(g13, hours), mean_hours(g11, hours)
        rows.append({
            "task": task, "short": SHORT.get(task, task),
            "prevalence": q1.get(task, np.nan),
            "adoption": p9["Use AI for part of the task"] + p9["AI does most or all of it"],
            "ai_most_all": p9["AI does most or all of it"],
            "tried_stopped": p9["Tried AI but stopped"],
            "hours_before": before, "hours_now": now, "hours_saved": before - now,
            "savings_pct": (before - now) / before * 100,
            "heavy_edit": p14.get("Significant edits or changes", 0) + p14.get("Major rework or mostly redone", 0),
            "base_task": int(g9.n_base.iloc[0]), "base_ai_users": int(g11.n_base.iloc[0]),
        })
    t = pd.DataFrame(rows).set_index("task")

    fs = lambda q: d[(d.question_number == q) & (d.demographic == "full_sample")]
    ob, on = mean_hours(fs(13), hours), mean_hours(fs(11), hours)
    p14 = fs(14).set_index("response").pct
    overall = {"before": ob, "now": on, "savings_pct": (ob - on) / ob * 100,
               "heavy_edit": p14["Significant edits or changes"] + p14["Major rework or mostly redone"]}

    mm = lambda s: (s - s.min()) / (s.max() - s.min()) * 100
    wa, ws, we = weights
    t["score_adoption"], t["score_savings"], t["score_editing"] = mm(t.adoption), mm(t.savings_pct), mm(-t.heavy_edit)
    t["priority_score"] = wa * t.score_adoption + ws * t.score_savings + we * t.score_editing
    t["rank"] = t.priority_score.rank(ascending=False, method="min").astype(int)
    hi_sav, hi_edit = t.savings_pct >= overall["savings_pct"], t.heavy_edit >= overall["heavy_edit"]
    t["quadrant"] = [QUADRANTS[(a, b)] for a, b in zip(hi_sav, hi_edit)]
    t["editing_offsets"] = (~hi_sav) & hi_edit
    t["small_base"] = t.base_ai_users < SMALL_BASE
    return t, overall


@st.cache_data
def evidence(d):
    """Strong = >=30 AI-using respondents AND savings above the all-task average
    under all three hour assumptions. Moderate = >=30 and savings > 0 under all
    three. Otherwise Limited."""
    tabs = {s: task_table(d, s) for s in SCENARIOS}
    t0 = tabs[MAIN][0]
    above = pd.concat([tabs[s][0].savings_pct >= tabs[s][1]["savings_pct"] for s in SCENARIOS], axis=1).all(axis=1)
    pos = pd.concat([tabs[s][0].savings_pct > 0 for s in SCENARIOS], axis=1).all(axis=1)
    ev = pd.Series("Limited", index=t0.index)
    ev[pos & ~t0.small_base] = "Moderate"
    ev[above & ~t0.small_base] = "Strong"
    rng = pd.concat([tabs[s][0].savings_pct for s in SCENARIOS], axis=1)
    return ev, rng.min(axis=1), rng.max(axis=1)


def segment_table(d):
    x = d[(d.question_number == 2) & (d.response == "None (no AI use)")].copy()
    x["use"], x["lo"], x["hi"] = 100 - x.pct, 100 - x.ci_hi, 100 - x.ci_lo
    return x


def time_dist(d, task=None):
    def one(q):
        r = d[d.question_number == q]
        r = r[(r.demographic == "task") & (r.demographic_value == task)] if task else r[r.demographic == "full_sample"]
        r = r[r.response.isin(BANDS)].set_index("response").pct.reindex(BANDS)
        return r / r.sum() * 100
    return pd.DataFrame({"Before AI": one(13), "Now": one(11)})


def edit_dist(d, task=None):
    order = ["Use as-is, no changes", "Minor edits or small fixes", "Significant edits or changes",
             "Major rework or mostly redone", "Not sure"]
    r = d[d.question_number == 14]
    r = r[(r.demographic == "task") & (r.demographic_value == task)] if task else r[r.demographic == "full_sample"]
    return r.set_index("response").pct.reindex(order)


# ----------------------------------------------------------------------------
# Chart helpers
# ----------------------------------------------------------------------------
def style(fig, height=420, xtitle=None, ytitle=None):
    fig.update_layout(
        height=height, margin=dict(l=10, r=30, t=30, b=10), plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family=FONT, size=14, color=INK), hoverlabel=dict(font_family=FONT),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None), bargap=0.25,
    )
    fig.update_xaxes(title=xtitle, gridcolor=GRID, zeroline=False, linecolor=GRID)
    fig.update_yaxes(title=ytitle, gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def hbar(labels, values, color=BLUE, fmt="{:.1f}%", highlight=None, xtitle=None, height=420, hover=None):
    colors = [color if (highlight is None or l in highlight) else GRAY for l in labels]
    fig = go.Figure(go.Bar(
        x=values, y=labels, orientation="h", marker=dict(color=colors, cornerradius=4),
        text=[fmt.format(v) for v in values], textposition="outside", cliponaxis=False,
        textfont=dict(color=INK), hovertemplate=hover or "%{y}: %{x:.1f}<extra></extra>",
    ))
    fig.update_xaxes(range=[0, max(values) * 1.18])
    return style(fig, height=height, xtitle=xtitle)


def kpi(col, value, label):
    col.markdown(f"<div class='kpi'><div class='v'>{value}</div><div class='l'>{label}</div></div>", unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
try:
    d = load()
except FileNotFoundError:
    st.error(f"Data file '{DATA_FILE}' not found. Place it in the same folder as app.py.")
    st.stop()

base_t, overall = task_table(d)
ev, ev_lo, ev_hi = evidence(d)
seg_all = segment_table(d)
use_all = float(seg_all[seg_all.demographic == "full_sample"].use.iloc[0])

# ----------------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------------
st.markdown("<div style='color:#257DE0;font-weight:700;letter-spacing:.08em;font-size:.8rem'>AI TASK PRIORITIZER</div>", unsafe_allow_html=True)
st.title("Where does workplace AI actually pay off?")
st.markdown(
    "A decision tool for leaders who decide **where to put AI licenses, training and support**. "
    "It combines three things US workers reported in July 2026: **how many use AI** for a task, "
    "**how much time** the task takes now vs. before AI, and **how much editing** AI output needs."
)

tab_over, tab_who, tab_task, tab_prio, tab_method = st.tabs(
    ["Overview", "Who uses AI", "Task explorer", "Priority ranking", "Method & data"]
)

# ----------------------------------------------------------------------------
# Overview
# ----------------------------------------------------------------------------
with tab_over:
    top = base_t.sort_values("priority_score", ascending=False)
    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, f"{use_all:.0f}%", "of employed US adults used an AI service in the past 7 days")
    kpi(c2, f"{overall['savings_pct']:.0f}%", f"less weekly time on tasks done with AI ({overall['before']:.1f} → {overall['now']:.1f} hours)")
    kpi(c3, f"{overall['heavy_edit']:.0f}%", "of AI-assisted tasks need significant edits or major rework")
    kpi(c4, top.short.iloc[0], "is the #1 task to prioritize (balanced weights)")

    st.markdown("### The answers in one view")
    answers = [
        ("RQ1 · Who adopts AI?",
         "Under-45s and college graduates. Clear gaps (non-overlapping 90% intervals) by age, education, race/ethnicity, region and income; none by gender or full- vs part-time work."),
        ("RQ2 · Where is AI used?",
         f"Designing IT systems leads ({base_t.loc['Designing computer or information systems','adoption']:.0f}% of workers who do it use AI); maintaining records is lowest ({base_t.loc['Maintaining operational records','adoption']:.0f}%). How common a task is says little about AI use."),
        ("RQ3 · Where does it save time?",
         "Explaining info to clients, advising, determining values or prices and analyzing data show strong evidence: savings above the all-task average under every hours assumption."),
        ("RQ4 · Does editing cancel the savings?",
         "Only for designing IT systems and developing policies & processes. Across tasks there is no consistent link between editing and savings."),
        ("RQ5 · Which tasks should we prioritize?",
         f"Top three: {', '.join(top.short.iloc[:3])}. Explaining info to clients ranks #1 under three of four weightings."),
    ]
    for q, a in answers:
        st.markdown(f"<div class='ans'><b>{q}</b><br>{a}</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='note'><b>How to read this tool.</b> All figures are survey-weighted percentages from a national poll. "
        "Time savings are <i>self-reported</i> and compare what workers say a task takes now with what they say it took before AI; "
        "they show where workers <i>experience</i> savings, not proof that AI caused them.</div>",
        unsafe_allow_html=True,
    )

# ----------------------------------------------------------------------------
# RQ1 Who uses AI
# ----------------------------------------------------------------------------
with tab_who:
    st.subheader("Who used AI in the past 7 days?")
    dim_label = st.selectbox("Compare workers by", list(DIMENSIONS.keys()))
    seg = seg_all[seg_all.demographic == DIMENSIONS[dim_label]]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=seg.demographic_value, y=seg.use, marker=dict(color=BLUE, cornerradius=4),
        error_y=dict(type="data", symmetric=False, array=seg.hi - seg.use, arrayminus=seg.use - seg.lo, color=INK, thickness=1.5, width=6),
        text=[f"{v:.1f}%" for v in seg.use], textposition="inside", insidetextanchor="start", textfont=dict(color="white", size=15),
        customdata=np.c_[seg.lo, seg.hi, seg.n_base],
        hovertemplate="%{x}<br>Used AI: %{y:.1f}%<br>90% range: %{customdata[0]:.1f}–%{customdata[1]:.1f}%<br>Respondents: %{customdata[2]}<extra></extra>",
    ))
    fig.add_hline(y=use_all, line=dict(color=ORANGE, dash="dash", width=2),
                  annotation_text=f"All workers {use_all:.1f}%", annotation_position="top right",
                  annotation_font_color=INK, annotation_bgcolor="white")
    fig.update_yaxes(range=[0, 85])
    fig = style(fig, 440, ytitle="% who used any AI service")
    fig.update_layout(bargap=0.45)
    st.plotly_chart(fig, width="stretch")

    hi_row, lo_row = seg.loc[seg.use.idxmax()], seg.loc[seg.use.idxmin()]
    clear = lo_row.hi < hi_row.lo
    msg = (f"**{hi_row.demographic_value}** ({hi_row.use:.1f}%) vs **{lo_row.demographic_value}** ({lo_row.use:.1f}%): "
           f"a gap of **{hi_row.use - lo_row.use:.1f} points**. ")
    msg += ("The 90% ranges do not overlap, so this is a **clear difference**." if clear else
            "The 90% ranges overlap, so treat this as **no clear difference**.")
    st.markdown(msg)
    if (seg.n_base < 150).any():
        small = ", ".join(f"{r.demographic_value} (n={r.n_base})" for r in seg[seg.n_base < 150].itertuples())
        st.markdown(f"<div class='warn'>Smaller groups, wider ranges: {small}. Read their exact values with care.</div>", unsafe_allow_html=True)
    st.caption("Black error bars show the published 90% confidence interval: the range where the true value most likely sits. "
               "Source: Q2, 'In the past 7 days, did you use any of the following AI services?' (100% minus 'None').")

# ----------------------------------------------------------------------------
# RQ2-RQ4 Task explorer
# ----------------------------------------------------------------------------
with tab_task:
    st.subheader("How AI use, time and editing differ by task")
    metric = st.radio(
        "Compare all ten tasks on",
        ["AI adoption", "Time saved per week", "Heavy editing needed"],
        horizontal=True,
    )
    if metric == "AI adoption":
        s = base_t.sort_values("adoption")
        fig = hbar(s.short, s.adoption, xtitle="% of workers doing the task who use AI for part or all of it")
        note = "Adoption = 'Use AI for part of the task' + 'AI does most or all of it' (Q9). 'Tried AI but stopped' is not counted as current use."
    elif metric == "Time saved per week":
        s = base_t.sort_values("savings_pct")
        fig = hbar(s.short, s.savings_pct, color=AQUA, xtitle="% reduction in average weekly hours (before AI → now)")
        fig.add_vline(x=overall["savings_pct"], line=dict(color=INK, dash="dot"),
                      annotation_text=f"All tasks {overall['savings_pct']:.0f}%", annotation_font_color=INK)
        note = "Average weekly hours now (Q11) vs before AI (Q13), using band midpoints. 'Now' includes time spent prompting and editing AI output."
    else:
        s = base_t.sort_values("heavy_edit")
        fig = hbar(s.short, s.heavy_edit, color=ORANGE, xtitle="% needing significant edits or major rework")
        fig.add_vline(x=overall["heavy_edit"], line=dict(color=INK, dash="dot"),
                      annotation_text=f"All tasks {overall['heavy_edit']:.0f}%", annotation_font_color=INK)
        note = "Heavy editing = 'Significant edits or changes' + 'Major rework or mostly redone' (Q14)."
    st.plotly_chart(fig, width="stretch")
    st.caption(note)

    st.divider()
    task = st.selectbox("Look closer at one task", base_t.sort_values("priority_score", ascending=False).index,
                        format_func=lambda x: SHORT.get(x, x))
    r = base_t.loc[task]
    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, f"{r.adoption:.0f}%", f"use AI for it ({r.ai_most_all:.0f}% let AI do most or all)")
    kpi(c2, f"{r.hours_saved:.1f} h", f"less per week ({r.hours_before:.1f} → {r.hours_now:.1f} h, −{r.savings_pct:.0f}%)")
    kpi(c3, f"{r.heavy_edit:.0f}%", "need heavy editing of AI output")
    kpi(c4, ev[task], f"evidence of savings (range {ev_lo[task]:.0f}–{ev_hi[task]:.0f}% across assumptions)")
    if r.small_base:
        st.markdown(f"<div class='warn'>Only {r.base_ai_users} AI-using respondents answered for this task (below 30). Treat these numbers as indicative.</div>", unsafe_allow_html=True)

    a, b = st.columns(2)
    td = time_dist(d, task)
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Before AI", x=td.index, y=td["Before AI"], marker=dict(color=GRAY, cornerradius=4),
                         hovertemplate="Before AI · %{x}: %{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Bar(name="Now", x=td.index, y=td["Now"], marker=dict(color=BLUE, cornerradius=4),
                         hovertemplate="Now · %{x}: %{y:.1f}%<extra></extra>"))
    a.markdown("**Weekly time on the task: how answers shift**")
    a.plotly_chart(style(fig, 360, ytitle="% of AI users"), width="stretch")
    ed = edit_dist(d, task)
    fig = hbar(ed.index[::-1], ed.values[::-1], color=ORANGE, highlight=["Significant edits or changes", "Major rework or mostly redone"], height=360)
    b.markdown("**How much editing AI output needs**")
    b.plotly_chart(fig, width="stretch")
    st.markdown(f"**Action category:** {r.quadrant}. {QUAD_MEANING[r.quadrant]}")

# ----------------------------------------------------------------------------
# RQ5 Priority ranking
# ----------------------------------------------------------------------------
with tab_prio:
    st.subheader("Which tasks should get AI investment first?")
    st.markdown(
        "Each task gets a **priority score from 0 to 100**. Three measures are each rescaled so the best task scores 100 "
        "and the weakest 0, then combined using the weights below. Move the sliders to reflect your organization's priorities."
    )
    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.3])
    w_a = c1.slider("Weight: adoption", 0, 10, 5, help="How many workers already use AI for the task")
    w_s = c2.slider("Weight: time savings", 0, 10, 5, help="% reduction in weekly hours")
    w_e = c3.slider("Weight: low editing", 0, 10, 5, help="Fewer outputs needing heavy edits")
    scen = c4.selectbox("Hours assumption", list(SCENARIOS.keys()), help="How each time band is converted to hours")
    tot = w_a + w_s + w_e
    if tot == 0:
        st.warning("Set at least one weight above zero.")
        st.stop()
    t, ov = task_table(d, scen, (w_a / tot, w_s / tot, w_e / tot))
    s = t.sort_values("priority_score")
    top3 = s.short.iloc[-3:].tolist()
    fig = go.Figure(go.Bar(
        x=s.priority_score, y=s.short, orientation="h",
        marker=dict(color=[QUAD_COLORS[q] for q in s.quadrant], cornerradius=4),
        text=[f"{v:.0f}" for v in s.priority_score], textposition="outside", cliponaxis=False, textfont=dict(color=INK),
        customdata=np.c_[s.adoption, s.savings_pct, s.heavy_edit, s.quadrant],
        hovertemplate="%{y}<br>Score %{x:.0f}<br>Adoption %{customdata[0]:.1f}%<br>Time saved %{customdata[1]:.1f}%"
                      "<br>Heavy editing %{customdata[2]:.1f}%<br>%{customdata[3]}<extra></extra>",
    ))
    fig.update_xaxes(range=[0, 112])
    a, b = st.columns([1.05, 1])
    a.markdown("**Priority ranking** (bar color = action category)")
    a.plotly_chart(style(fig, 470, xtitle="Priority score (0–100)"), width="stretch")

    fig = go.Figure()
    for q, col in QUAD_COLORS.items():
        g = t[t.quadrant == q]
        if g.empty:
            continue
        fig.add_trace(go.Scatter(
            x=g.savings_pct, y=g.heavy_edit, mode="markers+text", name=q, text=g.short,
            textposition=[LABEL_POS.get(i, "top center") for i in g.index], textfont=dict(size=11, color=INK),
            marker=dict(size=10 + g.adoption / 3, color=col, line=dict(color="white", width=2)),
            customdata=np.c_[g.adoption], hovertemplate="%{text}<br>Time saved %{x:.1f}%<br>Heavy editing %{y:.1f}%<br>Adoption %{customdata[0]:.1f}%<extra></extra>",
        ))
    fig.add_vline(x=ov["savings_pct"], line=dict(color=MUTED, dash="dot"))
    fig.add_hline(y=ov["heavy_edit"], line=dict(color=MUTED, dash="dot"))
    fig.update_xaxes(range=[min(5, t.savings_pct.min() - 4), t.savings_pct.max() + 6])
    fig.update_yaxes(range=[t.heavy_edit.min() - 5, t.heavy_edit.max() + 5])
    b.markdown("**Savings vs. editing** (bubble size = adoption; dotted lines = all-task averages)")
    b.plotly_chart(style(fig, 470, xtitle="% time saved per week", ytitle="% needing heavy editing"), width="stretch")

    st.markdown(f"**Top three right now:** {top3[2]}, {top3[1]}, {top3[0]}.")
    for q in QUAD_COLORS:
        names = ", ".join(t[t.quadrant == q].short)
        if names:
            st.markdown(f"<span class='tag' style='background:{QUAD_COLORS[q]}33'>{q}</span> {QUAD_MEANING[q]} <br><span style='color:#5B6175'>{names}</span>", unsafe_allow_html=True)
    with st.expander("See the full scoring table"):
        show = t.sort_values("priority_score", ascending=False)[
            ["short", "priority_score", "adoption", "savings_pct", "hours_saved", "heavy_edit", "quadrant", "base_ai_users"]]
        show.columns = ["Task", "Priority score", "Adoption %", "Time saved %", "Hours saved / week",
                        "Heavy editing %", "Action category", "AI-using respondents"]
        st.dataframe(show.round(1), hide_index=True, width="stretch")

# ----------------------------------------------------------------------------
# Method & data quality
# ----------------------------------------------------------------------------
with tab_method:
    st.subheader("How the numbers are built")
    st.markdown(
        """
**Data.** Epoch AI / Ipsos *Polling on AI usage*, fielded July 10–19, 2026 on the probability-based KnowledgePanel.
1,103 employed US adults; 3,008 rows of published weighted estimates (one row per question × answer × group). Licence: CC-BY.

**Approach: descriptive analytics.** The file holds group-level estimates, not one row per person, so the app describes and ranks; it does not predict or cluster.

**Key definitions**
- **Adoption (RQ2):** share of workers doing a task who use AI for part of it or let AI do most or all of it.
- **Time saved (RQ3):** change in average weekly hours, before AI (Q13) vs. now (Q11). Each time band is converted to hours at its midpoint
  (0.5, 3, 7.5, 15, 25). Midpoints are the standard way to average grouped data; because the same bands are used before and after, any bias
  in the midpoint largely cancels in the change. The low/high assumptions test this.
- **Strong evidence:** at least 30 AI-using respondents **and** savings above the all-task average under all three hour assumptions.
- **Heavy editing (RQ4):** significant edits + major rework (Q14). Editing **offsets** savings when a task is above the all-task heavy-editing rate
  **and** below the all-task savings rate.
- **Priority score (RQ5):** adoption, savings and low editing each rescaled 0–100 across the ten tasks, then averaged with the chosen weights.
        """
    )
    st.markdown("**Glossary of the data columns**")
    st.dataframe(pd.DataFrame({
        "Column": ["pct", "n", "n_base", "se", "ci_lo / ci_hi"],
        "Plain meaning": [
            "Weighted share of respondents giving that answer (%)",
            "Number of respondents giving that answer",
            "Number of respondents asked the question in that group (the denominator)",
            "Standard error: how much the estimate could vary from sample to sample",
            "Published 90% confidence interval: the likely range of the true value",
        ],
    }), hide_index=True, width="stretch")

    st.markdown("**Data quality checks**")
    q = pd.DataFrame({
        "Check": ["Missing values", "Duplicate rows", "Rows with fewer than 30 respondents in the base",
                  "Cells with 0%", "Q5 base vs. AI users (Q3/Q4)", "Q14 base vs. Q10–Q13"],
        "Result": [str(int(d.isna().sum().sum())), str(int(d.duplicated().sum())), f"{int((d.n_base < 30).sum())} (flagged)",
                   f"{int((d.pct == 0).sum())} (kept as true zeros)", "603 vs. 605 (2 people skipped Q5)", "798 vs. 797 (1 extra answer)"],
        "How handled": ["None needed", "None needed", "Warning shown; excluded from 'Strong' evidence",
                        "Not imputed", "Each question uses its own base; max effect 0.3 points", "Each question uses its own base; max effect 0.1 points"],
    })
    st.dataframe(q, hide_index=True, width="stretch")
    with st.expander("Browse the raw data"):
        st.dataframe(d.drop(columns=["question_verbatim", "response_verbatim", "small_base"]), width="stretch")
    st.download_button("Download task metrics (CSV)", base_t.round(2).to_csv().encode(), "task_metrics.csv", "text/csv")

st.caption("Data: Epoch AI / Ipsos, Polling on AI usage (July 2026), CC-BY. Self-reported, cross-sectional survey; associations, not causal effects. "
           "Built by Advik Bablani.")
