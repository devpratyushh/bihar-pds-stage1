"""Interactive supplement to the Stage 1 report. All inputs are published aggregates."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
REPO = "https://github.com/devpratyushh/bihar-pds-stage1"
INK, LIGHT = "#263845", "#e3e8eb"
BLUE, RUST, SLATE = "#246484", "#a45632", "#96a8b3"
STATES = dict(zip([*range(1, 26), *range(27, 38)], (
    "Jammu and Kashmir|Himachal Pradesh|Punjab|Chandigarh|Uttarakhand|Haryana|Delhi|"
    "Rajasthan|Uttar Pradesh|Bihar|Sikkim|Arunachal Pradesh|Nagaland|Manipur|Mizoram|"
    "Tripura|Meghalaya|Assam|West Bengal|Jharkhand|Odisha|Chhattisgarh|Madhya Pradesh|"
    "Gujarat|Dadra and Nagar Haveli and Daman and Diu|Maharashtra|Andhra Pradesh|"
    "Karnataka|Goa|Lakshadweep|Kerala|Tamil Nadu|Puducherry|Andaman and Nicobar Islands|"
    "Telangana|Ladakh").split("|"), strict=True))
FIFTHS = ["Lowest", "Second", "Middle", "Fourth", "Highest"]
st.set_page_config(page_title="Predicting household cereal shares in Bihar · Supplement", layout="wide")
st.html(ROOT / "assets/dashboard.css")


def read(name):
    return pd.read_csv(ROOT / "evidence" / (name + ".csv"))


def title(text, note="", figure=""):
    number = f'<div class="fig">Figure {figure}</div>' if figure else ""
    st.html(f'{number}<div class="title">{text}</div><div class="sub">{note}</div>')


def stats(*items):
    cells = "".join(f'<div class="stat">{k}<b>{v}</b><small>{sub}</small></div>'
                    for k, v, sub in items)
    st.html(f'<div class="stats">{cells}</div>')


def draw(fig, height=310):
    fig.update_layout(template="simple_white", plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)", barcornerradius=0, height=height, margin=dict(l=5,r=16,t=12,b=8),
                      font=dict(family="Arial", color=INK, size=13),
                      hoverlabel=dict(bgcolor="white", font_color=INK),
                      legend=dict(orientation="h", y=-.13, x=0, itemclick=False, itemdoubleclick=False),
                      bargap=.42, bargroupgap=.12, dragmode=False)
    fig.update_xaxes(showgrid=True, gridcolor=LIGHT, showline=False, ticks="", fixedrange=True,
                     zeroline=True, zerolinecolor="#869aa5", automargin=True)
    fig.update_yaxes(showline=False, ticks="", ticklabelstandoff=7, fixedrange=True, automargin=True,
                     autorange="reversed")
    st.plotly_chart(fig, theme=None, config={"displayModeBar":False}, use_container_width=True)


def bars(labels, series, unit="", decimals=1):
    fig = go.Figure()
    colors = {"State": RUST, "District": BLUE, "Reported": BLUE,
              "Allocated": RUST, "Missing": SLATE, "Kilograms": BLUE}
    for name, values in series.items():
        color = colors.get(name, BLUE)
        fmt = "%{x:." + str(decimals) + "f}" + unit
        fig.add_bar(x=values, y=list(labels), name=name, orientation="h", marker_color=color,
                    texttemplate=fmt, textposition="outside",
                    cliponaxis=False, hovertemplate="%{y} · " + name + "<br>" + fmt + "<extra></extra>")
    fig.update_layout(barmode="group", showlegend=len(series)>1)
    maximum = max(pd.Series(vals).max() for vals in series.values())
    fig.update_xaxes(range=[0, (maximum or 1)*1.24])
    return fig


def interval(df, labels, unit="%", color=BLUE):
    fig = go.Figure()
    fig.add_scatter(x=df.estimate, y=labels.loc[df.index], mode="markers",
                    marker=dict(color=color, size=10, line=dict(color="white",width=1.5)),
                    error_x=dict(type="data", symmetric=False, array=df.high-df.estimate,
                                 arrayminus=df.estimate-df.low, color=color, width=4, thickness=1.5),
                    customdata=df[["low","high","n"]],
                    hovertemplate=("%{y}<br>%{x:.2f}"+unit+"<br>95% interval · %{customdata[0]:.2f} to "
                                   "%{customdata[1]:.2f}"+unit+"<br>n = %{customdata[2]:,.0f}<extra></extra>"))
    lo, hi = min(df.low.min(),0), max(df.high.max(),0)
    pad = (hi-lo)*.09
    fig.update_xaxes(range=[lo-pad, hi+pad], ticksuffix=unit)
    if unit == "%":
        fig.update_xaxes(domain=[0,.84])
        for idx, value in df.estimate.items():
            fig.add_annotation(x=1,y=labels.at[idx],xref="paper",xanchor="right",
                               text=f"{value:.2f}%",showarrow=False,font=dict(size=12,color=INK))
    return fig


# Public source files only. URL parameters select keys, never filesystem paths.
SOURCES = {
    "stage_1_states": ("1.1", "State baselines", "evidence/stage_1_states.csv"),
    "stage_1_2_linkage": ("1.2", "Survey linkage", "evidence/stage_1_2_linkage.csv"),
    "reconciliation": ("1.3", "Group discrepancies", "evidence/reconciliation.csv"),
    "stage_1_3_totals": ("1.3", "Cereal totals", "evidence/stage_1_3_totals.csv"),
    "stage_1_cuts": ("1.4", "Spending thresholds", "evidence/stage_1_cuts.csv"),
    "stage_1_groups": ("1.4", "Group support", "evidence/stage_1_groups.csv"),
    "benchmarks": ("1.4", "Independent R checks", "evidence/stage_1_R.log"),
    "stage_1_precision": ("1.5", "Prediction estimates and intervals", "evidence/stage_1_precision.csv"),
    "archived": ("1.5", "Archived household estimates", "evidence/gag_household_mae_by_mpce_quintile_sector.csv"),
    "stage_1_supply": ("1.6", "Reported and allocated grain", "evidence/stage_1_supply.csv"),
    "nfsa": ("1.6", "NFSA allocation snapshots", "notes/nfsa.csv"),
}


def source_view(keys, scope):
    def label(key):
        phase, name, _ = SOURCES[key]
        return f"{phase}  ·  {name}"

    selected = st.selectbox("Source file", keys, format_func=label, key=f"file_{scope}")
    path = ROOT / SOURCES[selected][2]
    raw = path.read_bytes()
    if path.suffix == ".csv":
        # Preserve the published precision, blank fields and zero-padded survey codes.
        table = pd.read_csv(path, dtype=str, keep_default_na=False)
        st.caption(f"{path.name}   ·   {len(table):,} rows   ·   {len(table.columns)} columns")
        if st.radio("Display", ["Table", "Raw CSV"], horizontal=True, key=f"mode_{scope}",
                    label_visibility="collapsed") == "Table":
            st.dataframe(table, hide_index=True, width="stretch", height=min(430, 40+35*len(table)))
        else:
            st.code(raw.decode("utf-8"), language="text", height=410)
    else:
        st.caption(path.name)
        st.code(raw.decode("utf-8"), language="text")
    st.download_button("Download original file", raw, path.name,
                       "text/csv" if path.suffix == ".csv" else "text/plain", key=f"save_{scope}")


def source_page():
    title("Source data", "Original published aggregates and R output. Household records remain private.")
    source_view(list(SOURCES), "all")


def evidence(df, name, sources):
    with st.expander("Source data and downloads"):
        source_view(sources, name)
        st.download_button("Download analysis extract", df.to_csv(index=False), name+".csv", "text/csv")


P = read("stage_1_precision")
S = read("stage_1_states")
S.insert(1, "region", S.state.map(STATES))
G = read("stage_1_groups")


def overview():
    title("Stage 1 findings", "Six phases from sample selection to allocation. Open any row’s data to inspect the published values.")
    bihar = S[S.state.eq(10)].iloc[0]
    precision = P[(P.metric == "gain_pct") & (P.domain == "overall")].iloc[0]
    supply = read("stage_1_supply").query("state == 10")
    rice = supply.reported_pds_rice_pct
    gaps = read("reconciliation")
    results = [
        ("Sample", f"{precision.n:,} of {bihar.n:,} Bihar households met the prediction criteria.", "stage_1_states"),
        ("Coverage", f"{S.observed.sum():,} of {S.n.sum():,} Indian households had food records.", "stage_1_2_linkage"),
        ("Cereal quantities", f"Removing duplicate coarse grains resolved {gaps.old_gap_pp.ne(0).sum()} discrepancies across {len(gaps)} groups.", "reconciliation"),
        ("Spending", "Monthly spending per person matched published averages of ₹4,122 rural and ₹6,996 urban.", "benchmarks"),
        ("Prediction", f"District averages reduced error by {precision.estimate:.2f}% (95% interval {precision.low:.2f}–{precision.high:.2f}%).", "stage_1_precision"),
        ("Allocation", f"Rice made up {rice.min():.2f}–{rice.max():.2f}% of reported PDS grain in Bihar, close to the 80% allocation.", "stage_1_supply"),
    ]
    rows = "".join(f'<div class="phase-row"><span>1.{i}</span><b>{name}</b>'
                   f'<div>{finding}</div><a href="?source={key}" target="_self">Data ↗</a></div>'
                   for i,(name,finding,key) in enumerate(results,1))
    st.html(f'<div class="phase-list">{rows}</div>')


def fold_diagram():
    with st.expander("How were predictions tested?"):
        st.caption("959 survey areas · Five groups · Each household tested once")
        fold = st.radio("Test round", [1,2,3,4,5], horizontal=True)
        cells = []
        for i, letter in enumerate("ABCDE",1):
            bg, fg, role = (RUST, "white", "Test") if i == fold else (LIGHT, INK, "Train")
            cells.append(f'<div style="background:{bg};color:{fg};padding:12px 0;text-align:center">'
                         f'<b>{letter}</b><br>{role}</div>')
        st.html('<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:4px">'
                + "".join(cells) + "</div>")
        st.caption("Schematic · Both averages use the four training groups. "
                   "Unseen districts use the state average.")


def findings():
    a, b, gain = [P[P.metric.eq(m)].set_index("domain") for m in
                  ("uniform_mae_pp","district_mae_pp","gain_pct")]
    g = gain.loc["overall"]
    st.html(f"""
    <div class="abstract">For {g.n:,.0f} Bihar households, district averages reduced mean absolute error
    by <strong>{g.estimate:.2f}%</strong> compared with the state average
    (95% interval {g.low:.2f}–{g.high:.2f}%). Rice and wheat drove the gain.</div>
    """)
    left, right = st.columns(2, gap="large")
    labels = pd.Series(["Rice","Wheat","Coarse grains","Overall"],index=gain.index)
    with left:
        title("Prediction error by grain", "Mean absolute error in percentage points.", "S1a")
        draw(bars(labels, {"State":a.estimate,"District":b.estimate}, decimals=3),330)
    with right:
        title("Relative reduction in error", "Estimates and 95% bootstrap intervals.", "S1b")
        draw(interval(gain,labels),282)
        st.caption("The interval for coarse grains includes zero.")
    st.html(f"""<div class="footnote"><em>Notes.</em> Each of {g.psus:,.0f} survey areas was held out once
    in five rounds of prediction. The overall estimate weights the three grains equally.
    Intervals use 999 bootstrap samples. Prediction gains alone cannot establish welfare effects.
    </div>""")
    fold_diagram()
    evidence(P[P.metric.isin(["uniform_mae_pp","district_mae_pp","gain_pct"])],"grain_errors",["stage_1_precision"])


def households():
    df = P[P.domain.str.startswith("Q")].copy()
    df["sector"] = df.domain.str.split("_").str[1].str.title()
    df["fifth"] = df.domain.str[1].astype(int)
    title("Household outcomes by spending fifth", "Bihar households ranked by monthly spending per person.", "S2")
    outcome = st.radio("Outcome", ["Larger error","Smaller error","Unchanged"], horizontal=True,
                       label_visibility="collapsed")
    metric = {"Larger error":"worsened_pct","Smaller error":"improved_pct","Unchanged":"unchanged_pct"}[outcome]
    sel = df[df.metric.eq(metric)]
    for col, sector in zip(st.columns(2,gap="large"), ["Rural","Urban"]):
        part = sel[sel.sector.eq(sector)]
        with col:
            title(sector, f"{part.n.sum():,} households")
            fig = interval(part, pd.Series(FIFTHS,index=part.index),
                           color=BLUE if sector == "Rural" else RUST)
            fig.update_xaxes(range=[-1, max(20,sel.high.max()+5)])
            draw(fig,270)
    st.caption("Weighted share of households · 95% intervals. Changes within ±0.1 pp count as unchanged.")
    cuts = read("stage_1_cuts").query("state == 10")
    st.caption("Bihar spending cutoffs (₹)  ·  " + "   /   ".join(f"{v:,.2f}" for v in cuts.upper_inclusive))
    evidence(sel,"household_results",["stage_1_precision","stage_1_cuts","stage_1_groups","archived"])


def districts():
    df = P[P.metric.eq("mae_reduction_pp")].copy()
    df["code"] = df.domain.str[-2:]
    df = df.sort_values("estimate",ascending=False)
    valid = df[df.supported]
    stats(("Districts",len(df),f"{len(valid)} reported · {len(df)-len(valid)} withheld"),("Lower error",sum(valid.low>0),"Interval above zero"),
          ("Inconclusive",sum((valid.low<=0)&(valid.high>=0)),"Interval includes zero"),
          ("Higher error",sum(valid.high<0),"Interval below zero"))
    title("Prediction gains by district", "State error minus district error in percentage points. Positive values favour district averages.", "S3")
    choice = st.radio("Show",["Largest 10","Smallest 10","All supported"],horizontal=True)
    view = {"Largest 10":valid.head(10),"Smallest 10":valid.tail(10),"All supported":valid}[choice]
    draw(interval(view, "District "+view.code," pp"), 28*len(view)+65)
    st.caption("Pointwise 95% intervals. District 03 withheld · 2 survey areas and 850 valid draws.")
    evidence(df,"district_results",["stage_1_precision"])


def survey():
    files = read("stage_1_2_linkage").set_index("level")
    totals = read("stage_1_3_totals").set_index("measure").households
    rec = read("reconciliation")
    n, obs = files.at[1,"households"], files.at[5,"households"]
    pos = totals.positive_detail
    stats(("Registered", f"{n:,}","India · 15 files"),("Food records",f"{obs:,}",f"{n-obs:,} missing"),
          ("Positive cereal intake",f"{pos:,}",f"{obs-pos:,} observed zeros"),
          ("Groups supported",f"{G.supported.sum()} / {len(G)}","Spending fifth × sector"))
    a,b=st.columns(2,gap="large")
    with a:
        title("Cereal reconciliation","Group comparisons matching the survey subtotal.", "S4")
        counts = rec[["old_gap_pp","gap_pp"]].eq(0).sum()
        draw(bars(["Before","After"],{"Matches":counts},decimals=0),182)
        st.caption("Removing duplicate coarse grains resolved 22 discrepancies. Bihar was unchanged.")
    with b:
        title("National benchmarks","Independent R estimates against published averages.")
        log = (ROOT/"evidence/stage_1_R.log").read_text().splitlines()
        vals = [float(v) for line in log[2:4] for v in line.split()[1:]]
        st.dataframe(pd.DataFrame({"Monthly per person":["Rural · ₹","Urban · ₹","Rural · kg","Urban · kg"],
                                   "Estimate":[f"{v:,.2f}" for v in vals],"Published":["4,122","6,996","9.35","8.02"]}),
                     hide_index=True,width="stretch")
        st.caption("Spending and cereal intake match at publication precision.")
    title("Missing food records", "Ten states with the most missing records · unweighted counts", "S5")
    missing = S.assign(missing=S.n-S.observed).nlargest(10,"missing")
    draw(bars(missing.region,{"Missing":missing.missing},decimals=0),335)
    with st.expander("Which spending groups lacked support?"):
        st.caption("Minimums · 30 households, 5 areas and an effective sample size of 20.")
        failures = G[~G.supported].copy()
        failures["state"] = failures.state.map(STATES)
        failures["sector"] = failures.sector.map({1:"Rural",2:"Urban"})
        st.dataframe(failures.drop(columns="supported").round(1).rename(columns={
            "state":"Region", "q":"Fifth", "sector":"Sector", "n":"Households",
            "psus":"Areas", "kish_n":"Effective n"}),hide_index=True,width="stretch")
    evidence(files.reset_index(),"survey_audit",["stage_1_2_linkage","stage_1_3_totals","reconciliation","benchmarks","stage_1_groups"])


def states():
    regions = sorted(STATES,key=STATES.get)
    state = st.selectbox("State or union territory",regions,index=regions.index(10),format_func=STATES.get)
    r = S[S.state.eq(state)].iloc[0]
    stats(("Cereals",f"{r.total:.2f} kg","Per household · 30 days"),
          ("Public distribution",f"{r.pds:.2f} kg","Free and paid PDS grain"),
          ("Other sources",f"{r.non_pds:.2f} kg","Includes home production"),
          ("Food records",f"{r.observed:,}",f"{r.n:,} registered"))
    a,b = st.columns(2,gap="large")
    with a:
        title("Cereal mix","Survey-weighted kg per household over 30 days.", "S6a")
        draw(bars(["Rice","Wheat","Coarse grains","Other cereals"],
                  {"Kilograms":[r.rice,r.wheat,r.coarse,r.other_cereal]},decimals=2),245)
    with b:
        title("Rice share of PDS grain", "Survey windows and corresponding allocation snapshots.", "S6b")
        supply = read("stage_1_supply").query("state == @state").sort_values("as_of").copy()
        supply["window"] = ["Aug–Nov 2023","Dec 23–Mar 24","Apr–Aug 2024"]
        series = {"Reported":supply.reported_pds_rice_pct,"Allocated":supply.allocated_rice_pct}
        known = {k:v for k,v in series.items() if v.notna().any()}
        if known:
            fig = bars(supply.window, known, "%", 2)
            fig.update_xaxes(range=[0,134],tickvals=[0,25,50,75,100])
            draw(fig,288)
        if any(v.isna().any() for v in series.values()):
            st.caption("Blank shares are unavailable. A zero allocation total has no rice share.")
    st.caption("Allocations describe planned supply. They cannot confirm delivery or leakage.")
    title("State and union territory comparison", figure="S7")
    fields = {"Coarse grain share (%)":"coarse_pct","Cereal intake (kg)":"total","PDS intake (kg)":"pds"}
    key = st.radio("Measure",list(fields),horizontal=True,label_visibility="collapsed")
    field = fields[key]
    ranked = S.sort_values(field,ascending=False)
    shown = ranked if st.checkbox("Show all 36") else ranked[ranked.index.isin(ranked.head(8).index) | ranked.state.eq(state)]
    fig = bars(shown.region.replace({"Dadra and Nagar Haveli and Daman and Diu":"DNH and DD","Andaman and Nicobar Islands":"A&N Islands"}),{key:shown[field]},"%" if field=="coarse_pct" else "",2)
    fig.update_traces(marker_color=[BLUE if v==state else SLATE for v in shown.state])
    draw(fig, len(shown)*30+60)
    st.caption(f"Blue · {STATES[state]}   /   Grey · other regions")
    evidence(supply,"allocation_windows",["stage_1_supply","stage_1_states","nfsa"])
    st.download_button("Download all state averages",S.to_csv(index=False),"states.csv","text/csv")


st.html(f"""
<header>
<div class="paperline"><span>Stage 1 &nbsp; / &nbsp; Research supplement</span>
<a href="{REPO}/blob/main/report.pdf">Read the report (PDF)</a></div>
<div role="heading" aria-level="1" class="paper-title">Predicting household cereal shares in Bihar</div>
<div class="byline">Pratyush Mishra, IIT Bombay &nbsp; · &nbsp; Household Consumption Expenditure Survey, 2023–24</div>
</header>
""")
pages = {"Overview":overview, "Survey checks":survey, "Households":households,
         "Findings":findings, "Districts":districts, "States & PDS":states, "Source data":source_page}
requested = st.query_params.get("source")
if requested in SOURCES and st.session_state.get("opened_source") != requested:
    st.session_state.opened_source = requested
    st.session_state.navigation = "Source data"
    st.session_state.file_all = requested
page = st.radio("Explore",list(pages),key="navigation",horizontal=True,label_visibility="collapsed")
pages[page]()
st.divider()
st.caption(f"MoSPI · Household Consumption Expenditure Survey 2023–24   /   "
           f"[Two-page report]({REPO}/blob/main/report.pdf)   ·   [Methods]({REPO}/blob/main/stage_1.md)"
           f"   ·   [GitHub]({REPO})   ·   [Survey source](https://microdata.gov.in/NADA/index.php/catalog/237)")
