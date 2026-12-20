# Stage 1 · Survey validation and state baselines

**Bihar’s district baskets reduced held-out cereal mix error by 9.36%** (95% bootstrap interval 3.52%–11.30%). Average error fell from 4.306 to 3.903 percentage points. The district basket still fit worse for 32.05%–48.90% of households across ten spending and sector groups. This measures prediction accuracy. It cannot establish a welfare or nutrition effect.

The [precision table](evidence/stage_1_precision.csv) supersedes the earlier 499-replicate intervals. The archived point estimates remain reproducible. The 17,255 Bihar households in the workflow are the register. The estimates use 17,185 with positive cereal quantities and complete model inputs.

## 1.1–1.3 · Sample and quantities

The [survey audit](evidence/stage_1_2_linkage.csv) covers 261,953 households. The [grain reconciliation](evidence/reconciliation.csv) resolves all 22 discrepancies across 398 comparisons. The private register in `data/interim/stage_1.csv` keeps all households. The 708 missing food files have blank quantities. The 256,277 positive cereal totals match item 129. The other 4,968 observed files have no positive cereal quantity. Grain measures are kilograms per household over 30 days.

The [state table](evidence/stage_1_states.csv) uses the 261,245 observed files, including observed zero amounts. Older composition tables used the whole register. Free and other PDS quantities are added once. Other sources can include home production. Item 122 is separate from the three named grains and included in the share denominator. Bihar averages 51.19 kg of cereals, including 15.43 kg from PDS and 35.76 kg from other sources.

## 1.4 · Spending and groups

For Level 14, convert 7-day totals by 30/7 and annual totals by 30/365. Exclude imputed rent (539). Divide each questionnaire’s monthly spending by its own visit size and sum. National MPCE uses household weight times food-visit size. [Independent R calculations](evidence/stage_1_R.log) from the questionnaire totals reproduce ₹4,121.78 rural and ₹6,996.25 urban, the published values after rounding.

For each state, pool eligible rural and urban households, order MPCE rounded to paise and use the first value reaching each fifth of household weight. Keep all ties at the boundary in the lower group. Cross with sector afterwards (1 rural, 2 urban). The [cutoffs](evidence/stage_1_cuts.csv) in Bihar are ₹2,854.98, ₹3,469.99, ₹4,078.62 and ₹5,056.99. Each has one observation. R confirms all ten counts. These are sample-based spending groups for consumption analysis, distinct from official population fractiles. Code 0 means ineligible.

[Support checks](evidence/stage_1_groups.csv) require 30 households, five PSUs and Kish effective size of 20, calculated as squared sum of weights over sum of squared weights. Six of 360 groups fall below these analyst-selected thresholds. All ten Bihar groups pass. Kish size only captures unequal weighting.

## 1.5 · Weights and uncertainty

The [release README](https://microdata.gov.in/NADA/index.php/catalog/237/download/3950) specifies MLT divided by 100. All 29,587 FSU and second-stage stratum combinations have constant weights. The official three-field household key is unique. [NSS Report 592, Appendix B §§3.2–3.5](https://www.mospi.gov.in/sites/default/files/publication_reports/Final_Report_HCES_2023-24L.pdf#page=161) sums both subsamples across ten panels and uses the third visit for combined MPCE. No further division by 2 or 10 is applied. The register stores raw weight and final_weight. Their common scale cancels in ratios.

The Bihar analysis keeps five PSU folds fixed. Each training set supplies weighted statewide and district mean shares, with statewide fallback for unseen districts. Error averages absolute deviations across rice, wheat and coarse shares. A change within 0.1 percentage points counts as unchanged. This reconstructed convention matches all 30 archived percentages within 0.0000005 points. The original classification code was unavailable.

The 999 Rao–Wu-style replicates (seed 202412) draw n−1 PSUs with replacement per stratum, scaling multiplicities by n/(n−1). Three singleton strata stay fixed among 52 sector × stratum × substratum groups covering 959 PSUs. Each replicate refits the baskets. Intervals use the 2.5th and 97.5th percentiles conditional on folds and spending boundaries. They omit uncertainty from fixing singleton PSUs and boundaries. Require at least 950 valid draws and the support checks above. District 03 has only two PSUs and 850 valid draws, so its estimate is withheld.

In the poorest urban group (237 households), 41.17% improved (35.04%–59.07%) and 44.38% worsened (34.86%–60.28%). These marginal intervals do not establish which share is larger.

## 1.6 · Allocation benchmark

The [seasonal table](evidence/stage_1_supply.csv) links 108 state-periods to [NFSA allocations](notes/nfsa.csv). The fallback uses DFPD Foodgrain Bulletin page 25 for [August 2023](https://dfpd.gov.in/WriteReadData/FoodBulletinUploadDocuments/603b749b-7506-424f-943e-bdbe03509715_FoodgrainBulletinforAugust2023.pdf#page=25), [December 2023](https://dfpd.gov.in/WriteReadData/FoodBulletinUploadDocuments/db045e22-a15b-49bd-ac0e-f2a715589536_Foodgrain%20Bulletin%20for%20December%2C2023.pdf#page=25) and [May 2024](https://dfpd.gov.in/WriteReadData/FoodBulletinUploadDocuments/d14502d5-30a8-42c0-af46-d1804f9d1e7f_foodgrain%20Bulletin%20for%20May%2C2024.pdf#page=25). Normal monthly allocations are in tonnes. Tide-over amounts are separate. Shares use component sums to accommodate rounding.

| Food interview window | Allocation snapshot | Bihar rice allocation | Rice share of reported PDS grain | Observed households |
|---|---|---:|---:|---:|
| Aug–Nov 2023 | 9 Sep 2023 | 80.00% | 80.79% | 3,460 |
| Dec 2023–Mar 2024 | 2 Jan 2024 | 80.00% | 80.43% | 6,880 |
| Apr–Aug 2024 | 31 May 2024 | 80.00% | 79.41% | 6,906 |

The last window includes August 2024 interviews recorded in Level 15. Lakshadweep has no observations in the first window. The windows are descriptive comparisons using pooled weights. Snapshots cannot verify month-by-month availability, actual issues or household receipt. Do not infer leakage from the differences.

## Checks before expansion

[NSS Report 592, Table 3.7](https://www.mospi.gov.in/sites/default/files/publication_reports/Final_Report_HCES_2023-24L.pdf#page=52) reports 30-day cereal kg per person falling from 9.61 to 9.35 rural and 8.05 to 8.02 urban between 2022–23 and 2023–24. The current reconstruction reproduces both later figures using full food-visit population denominators for this benchmark only. The earlier round uses the published series. No household linkage or district trend is assumed.

A 10% coarse-grain share screen identifies Karnataka (19.02%), Gujarat (11.98%) and Rajasthan (10.40%). Maharashtra is close at 9.54%. Bihar is at 0.24%. These are ratios of weighted quantities. Check changing allocations before transferring Bihar’s basket model.

[Shrinivas and colleagues](https://thedocs.worldbank.org/en/doc/79b87fd1851d9e0a0e3e090ec8f2113f-0050022025/original/shrinivas-et-al-2025-food-transfers-and-child-nutrition-evidence-from-india-s-public-distribution-system.pdf#page=35) find that larger transfers can change cereal consumption. [Research on farmers’ market participation](https://www.sciencedirect.com/science/article/pii/S0304387823000858) also considers production responses. Observed consumption may already reflect the transfer. A causal ranking of alternative baskets requires separate evidence.

Keep the household file private. Access to survey microdata requires [authorization from the survey provider](https://microdata.gov.in/NADA/index.php/catalog/237/get-microdata). [Reproduction instructions](README.md#recompile-and-verify)
