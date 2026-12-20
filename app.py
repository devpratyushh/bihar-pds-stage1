"""Read-only Stage 1 dashboard. All inputs are published aggregates."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
REPO = "https://github.com/devpratyushh/bihar-pds-stage1"
INK, GREY, LIGHT = "#171717", "#aaa", "#eaeaea"
STATES = dict(zip([*range(1, 26), *range(27, 38)], (
    "Jammu and Kashmir|Himachal Pradesh|Punjab|Chandigarh|Uttarakhand|Haryana|Delhi|"
    "Rajasthan|Uttar Pradesh|Bihar|Sikkim|Arunachal Pradesh|Nagaland|Manipur|Mizoram|"
    "Tripura|Meghalaya|Assam|West Bengal|Jharkhand|Odisha|Chhattisgarh|Madhya Pradesh|"
    "Gujarat|Dadra and Nagar Haveli and Daman and Diu|Maharashtra|Andhra Pradesh|"
    "Karnataka|Goa|Lakshadweep|Kerala|Tamil Nadu|Puducherry|Andaman and Nicobar Islands|"
    "Telangana|Ladakh").split("|"), strict=True))
FIFTHS = ["Lowest", "Second", "Middle", "Fourth", "Highest"]
st.set_page_config(page_title="Cereal consumption · Stage 1", layout="wide")
st.html("""
<style>
.stMainBlockContainer{max-width:1220px;padding-top:3.5rem;padding-bottom:3rem}
.eyebrow{font:600 11px/1.5 Arial;letter-spacing:2px;color:#555}
.mast{font:normal clamp(30px,3.6vw,48px)/1.14 Georgia,serif;letter-spacing:-1.6px;margin:7px 0 12px}
.title{font:normal 24px/1.25 Georgia,serif;letter-spacing:-.5px;margin:6px 0}
.sub{font:14px/1.5 Arial;color:#585858}
.stats{display:grid;grid-template-columns:repeat(4,1fr);border-top:1.5px solid #171717;
border-bottom:1px solid #ccc;padding:18px 0;gap:16px;margin:4px 0 12px}
.stat{font:13px/1.4 Arial;color:#535353}
.stat b{display:block;font:normal clamp(26px,3vw,39px)/1.3 Georgia;color:#111;letter-spacing:-1px}
.stat small{font:12px/1.45 Arial;color:#656565}
@media(max-width:740px){.stats{grid-template-columns:repeat(2,1fr)}.stMainBlockContainer{padding:3.7rem 1rem 2rem}}
.st-key-navigation [role=radiogroup]{gap:1.6rem;row-gap:.5rem}
.st-key-navigation label{margin:0!important;padding:0 0 5px!important;border-bottom:2px solid transparent}
.st-key-navigation label>div:first-child{display:none}
.st-key-navigation label:has(input:checked){border-color:#181818}
.st-key-navigation label:has(input:checked) p{font-weight:600}
.st-key-navigation label:focus-within{outline:1px dotted #777}
a{color:#333!important}
</style>""")


def read(name):
    return pd.read_csv(ROOT / "evidence" / (name + ".csv"))


def title(text, note=""):
    st.html(f'<div class="title">{text}</div><div class="sub">{note}</div>')


def stats(*items):
    cells = "".join(f'<div class="stat">{k}<b>{v}</b><small>{sub}</small></div>'
                    for k, v, sub in items)
    st.html(f'<div class="stats">{cells}</div>')


def draw(fig, height=310):
    fig.update_layout(template="simple_white", plot_bgcolor="white", height=height, margin=dict(l=5,r=16,t=12,b=8),
                      font=dict(family="Arial", color=INK, size=13),
                      hoverlabel=dict(bgcolor="white", font_color=INK),
                      legend=dict(orientation="h", y=-.18, x=0, itemclick=False, itemdoubleclick=False),
                      bargap=.36, bargroupgap=.12, dragmode=False)
    fig.update_xaxes(showgrid=True, gridcolor=LIGHT, showline=False, ticks="", fixedrange=True,
                     zeroline=True, zerolinecolor="#777", automargin=True)
    fig.update_yaxes(showline=False, ticks="", ticklabelstandoff=7, fixedrange=True, automargin=True,
                     autorange="reversed")
    st.plotly_chart(fig, theme=None, config={"displayModeBar":False}, use_container_width=True)


def bars(labels, series, unit="", decimals=1):
    fig = go.Figure()
    for (name, values), color in zip(series.items(), [INK, GREY, "#ddd", "#666"]):
        fmt = "%{x:." + str(decimals) + "f}" + unit
        fig.add_bar(x=values, y=list(labels), name=name, orientation="h", marker_color=color,
                    texttemplate=fmt, textposition="outside",
                    cliponaxis=False, hovertemplate="%{y} · " + name + "<br>" + fmt + "<extra></extra>")
    fig.update_layout(barmode="group", showlegend=len(series)>1)
    maximum = max(pd.Series(vals).max() for vals in series.values())
    fig.update_xaxes(range=[0, (maximum or 1)*1.24])
    return fig


def interval(df, labels, unit="%"):
    fig = go.Figure()
    fig.add_scatter(x=df.estimate, y=labels.loc[df.index], mode="markers",
                    marker=dict(color=INK, size=10),
                    error_x=dict(type="data", symmetric=False, array=df.high-df.estimate,
                                 arrayminus=df.estimate-df.low, color="#555", width=3, thickness=1.5),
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
                               text=f"{value:.2f}%",showarrow=False,font=dict(size=12))
    return fig


def evidence(df, name, sources):
    with st.expander("Data and verification"):
        st.markdown(" · ".join(f"[{s}.csv]({REPO}/blob/main/evidence/{s}.csv)" for s in sources))
        st.dataframe(df, hide_index=True, width="stretch")
        st.download_button("Download CSV", df.to_csv(index=False), name+".csv", "text/csv")


P = read("stage_1_precision")
S = read("stage_1_states")
S.insert(1, "region", S.state.map(STATES))
G = read("stage_1_groups")


def fold_diagram():
    with st.expander("How were predictions tested?"):
        st.caption("959 survey areas · Five groups · Each household tested once")
        fold = st.radio("Test round", [1,2,3,4,5], horizontal=True)
        cells = []
        for i, letter in enumerate("ABCDE",1):
            bg, fg, role = (INK, "white", "Test") if i == fold else (LIGHT, INK, "Train")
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
    stats(("Lower prediction error",f"{g.estimate:.2f}%",f"95% interval · {g.low:.2f}–{g.high:.2f}%"),
          ("State average",f"{a.at['overall','estimate']:.3f}","Mean absolute error · pp"),
          ("District average",f"{b.at['overall','estimate']:.3f}","Mean absolute error · pp"),
          ("Bihar households",f"{g.n:,.0f}",f"{g.psus:.0f} survey areas · 5 folds"))
    left, right = st.columns(2, gap="large")
    labels = pd.Series(["Rice","Wheat","Coarse grains","Overall"],index=gain.index)
    with left:
        title("Prediction error", "Mean absolute error in percentage points (pp). Lower is better.")
        draw(bars(labels, {"State":a.estimate,"District":b.estimate}, decimals=3),330)
    with right:
        title("Reduction in error", "Relative gain and 95% intervals from 999 bootstrap samples.")
        draw(interval(gain,labels),282)
        st.caption("The coarse-grain interval crosses zero.")
    st.markdown("**Rice and wheat drove the gain.** Better predictions alone cannot establish a welfare benefit.")
    fold_diagram()
    evidence(P[P.metric.isin(["uniform_mae_pp","district_mae_pp","gain_pct"])],"grain_errors",["stage_1_precision"])


def households():
    df = P[P.domain.str.startswith("Q")].copy()
    df["sector"] = df.domain.str.split("_").str[1].str.title()
    df["fifth"] = df.domain.str[1].astype(int)
    title("Who was harder to predict?", "Bihar · Spending fifths use monthly expenditure per person.")
    outcome = st.radio("Outcome", ["Larger error","Smaller error","Unchanged"], horizontal=True,
                       label_visibility="collapsed")
    metric = {"Larger error":"worsened_pct","Smaller error":"improved_pct","Unchanged":"unchanged_pct"}[outcome]
    sel = df[df.metric.eq(metric)]
    for col, sector in zip(st.columns(2,gap="large"), ["Rural","Urban"]):
        part = sel[sel.sector.eq(sector)]
        with col:
            title(sector, f"{part.n.sum():,} households")
            fig = interval(part, pd.Series(FIFTHS,index=part.index))
            fig.update_xaxes(range=[-1, max(20,sel.high.max()+5)])
            draw(fig,270)
    st.caption("Weighted share of households · 95% intervals. Changes within ±0.1 pp count as unchanged.")
    cuts = read("stage_1_cuts").query("state == 10")
    st.caption("Bihar spending cutoffs (₹)  ·  " + "   /   ".join(f"{v:,.2f}" for v in cuts.upper_inclusive))
    evidence(sel,"household_results",["stage_1_precision","stage_1_cuts","stage_1_groups"])


def districts():
    df = P[P.metric.eq("mae_reduction_pp")].copy()
    df["code"] = df.domain.str[-2:]
    df = df.sort_values("estimate",ascending=False)
    valid = df[df.supported]
    stats(("Districts",len(df),f"{len(valid)} reported · {len(df)-len(valid)} withheld"),("Lower error",sum(valid.low>0),"Interval above zero"),
          ("Inconclusive",sum((valid.low<=0)&(valid.high>=0)),"Interval includes zero"),
          ("Higher error",sum(valid.high<0),"Interval below zero"))
    title("Where did district averages help?", "State error minus district error · Positive values favour district averages.")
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
        title("Cereal reconciliation","Group comparisons matching the survey subtotal.")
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
    title("Missing food records", "Ten states with the most missing records · unweighted counts")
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
    evidence(files.reset_index(),"survey_audit",["stage_1_2_linkage","stage_1_3_totals","reconciliation"])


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
        title("Cereal mix","Survey-weighted kg per household · 30 days")
        draw(bars(["Rice","Wheat","Coarse grains","Other cereals"],
                  {"Kilograms":[r.rice,r.wheat,r.coarse,r.other_cereal]},decimals=2),245)
    with b:
        title("Rice share of PDS grain", "Survey windows and corresponding allocation snapshots")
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
    title("Compare states and union territories")
    fields = {"Coarse grain share (%)":"coarse_pct","Cereal intake (kg)":"total","PDS intake (kg)":"pds"}
    key = st.radio("Measure",list(fields),horizontal=True,label_visibility="collapsed")
    field = fields[key]
    ranked = S.sort_values(field,ascending=False)
    shown = ranked if st.checkbox("Show all 36") else ranked[ranked.index.isin(ranked.head(8).index) | ranked.state.eq(state)]
    fig = bars(shown.region.replace({"Dadra and Nagar Haveli and Daman and Diu":"DNH and DD","Andaman and Nicobar Islands":"A&N Islands"}),{key:shown[field]},"%" if field=="coarse_pct" else "",2)
    fig.update_traces(marker_color=[INK if v==state else GREY for v in shown.state])
    draw(fig, len(shown)*30+60)
    st.caption(f"Black · {STATES[state]}   /   Grey · other regions")
    evidence(supply,"allocation_windows",["stage_1_supply","stage_1_states"])
    st.download_button("Download all state averages",S.to_csv(index=False),"states.csv","text/csv")


st.html('<div class="eyebrow">IIT BOMBAY &nbsp; / &nbsp; STAGE 1 &nbsp; · &nbsp; HCES 2023–24</div>'
        '<div class="mast">Cereal consumption in Bihar</div>')
pages = {"Findings":findings, "Households":households, "Districts":districts,
         "Survey checks":survey, "States & PDS":states}
page = st.radio("Explore",list(pages),key="navigation",horizontal=True,label_visibility="collapsed")
pages[page]()
st.divider()
st.caption(f"MoSPI · Household Consumption Expenditure Survey 2023–24   /   "
           f"[Two-page report]({REPO}/blob/main/report.pdf)   ·   [Methods]({REPO}/blob/main/stage_1.md)"
           f"   ·   [GitHub]({REPO})   ·   [Survey source](https://microdata.gov.in/NADA/index.php/catalog/237)")
