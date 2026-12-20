# Bihar cereal mix · Stage 1

[Read the two-page PDF · Findings and six computation steps](report.pdf)  
**[Supplement S1 · Interactive Streamlit app](#interactive-research-supplement)**<br>
[Additional detail · 12 computations (optional)](computations.pdf)  
[Full Stage 1 notes and supporting evidence](stage_1.md)

[Combined PDF source](report.tex) · [Table source](computations.tex) · [Estimates and intervals](evidence/stage_1_precision.csv)

## Interactive research supplement

**Supplement S1** accompanies the [two-page report](report.pdf). Explore the grain estimates in Table 1, the household comparisons in Figure 1 and the five prediction rounds in Figure 2.

[Download the app and data (ZIP)](https://github.com/devpratyushh/bihar-pds-stage1/archive/refs/heads/main.zip) · [View the Streamlit source](app.py) · [Setup instructions](#run-the-supplement)

![Stage 1 results by phase with links to the source tables](dashboard.png)

### Run the supplement

Extract the ZIP and open a terminal in the folder containing \`app.py\`. Use Python 3.12. Only the committed aggregates in [evidence](evidence/) and the R benchmark log are needed. The app never opens the private register.

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m streamlit run app.py

Open [the supplement on your computer](http://127.0.0.1:8501/) while the server is running. The PDF's Streamlit and source table links use this local address. Start the app on port 8501 before following them. On Windows use the environment's Scripts/python.exe. Run `.venv/bin/python test_dashboard.py` for the control and chart checks.

| View | Explore |
| --- | --- |
| Overview | Read the six findings in order and open each phase’s data. |
| Source data | Inspect the ten published CSVs and R log, switch between table and raw text, or download the original file. |
| Findings | Compare state and district prediction errors, relative gains and the five-fold test diagram. |
| Households | Switch between larger, smaller and unchanged errors by spending fifth and sector. |
| Districts | Rank Bihar survey codes by absolute error reduction. Hover for sample sizes and pointwise 95% intervals. |
| Survey checks | Inspect coverage, grain reconciliation and independently reproduced benchmarks. |
| States & PDS | Select one of 36 states or union territories. Compare grain quantities, reported rice shares and allocations. |

The supplement displays precomputed weighted estimates. Filters do not rerun the bootstrap. Blank shares indicate missing or undefined values. The reference dates in the allocation CSV are snapshots, not monthly delivery dates.

## Recompile and verify

From the repository root with Python 3 and Tectonic installed, run

    python3 verify.py
    tectonic report.tex
    tectonic computations.tex
    git diff --exit-code -- metrics.tex bars.tex

The report uses Georgia on macOS and falls back to Latin Modern elsewhere. Line breaks may differ.

The script checks the aggregate sample counts, reconciliation, national benchmarks, Bihar quantities, support flags and allocation comparisons. It recomputes relative gains from the two MAEs and checks that the three outcome shares sum to 100% in each group. It regenerates the grain table and chart inputs. Prose is edited manually. The committed inputs also allow direct compilation with XeLaTeX.

## Reading the evidence

* The survey audit uses the linkage, totals and states files in evidence/. The final Bihar count is the sum across eligible groups. The reconciliation file retains only the before and after percentage-point gaps for 398 comparisons. The R log records the national estimates and Bihar cutoffs.
* The supply file joins three allocation dates to survey windows. State 10 is Bihar. The source quantities in notes/nfsa.csv are tonnes. Allocated shares exclude tide-over grain. The [HCES release](https://microdata.gov.in/NADA/index.php/catalog/237) and [NSS Report 592](https://www.mospi.gov.in/sites/default/files/publication_reports/Final_Report_HCES_2023-24L.pdf) document survey design and benchmarks.
* Figure 1 uses worsened_pct and its 95% bootstrap limits. Q1 through Q5 are household-weighted spending fifths within state, with ties retained below the cutoff. Sector 1 is rural and 2 urban. Kish effective size is the squared sum of weights divided by the sum of squared weights.
* Precision rows give percentile limits conditional on five fixed folds and spending boundaries. Resampling uses seed 202412 and 999 refits. District 03 has two survey areas and 850 valid draws, below the five-area and 950-draw minima. Exclude unsupported rows. District MAE reductions are in percentage points, while gain_pct is relative.

## Refit with authorized data

The report rebuild uses saved aggregates. To independently refit the prediction model, supply the original HCES 2023–24 CSVs under data/raw/hces/ with original LEVEL - NN filenames. Use Python 3 with NumPy and pandas, plus R for the independent check. Run from the repository root.

    mkdir -p data/interim outputs/tables
    cp evidence/gag_household_mae_by_mpce_quintile_sector.csv outputs/tables/
    python3 code/stage_1_build.py
    python3 code/stage_1.py
    python3 code/stage_1_supply.py
    Rscript code/stage_1_check.R
    diff -u evidence/stage_1_precision.csv outputs/tables/stage_1_precision.csv

The archived group table checks the reconstructed tie rule. Compare numeric precision if runtime versions affect final decimal places. The original linkage and reconciliation audits are supplied as aggregate evidence. Keep survey files and the rebuilt register private. The repository contains aggregate evidence only. Access to unit records is governed by the survey provider.
