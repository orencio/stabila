# Euro and peseta monetary depreciation

Technical methodology and data dictionary for the application version in [VERSION](../VERSION). Related approved requirements include [REQ-002, REQ-003, REQ-008, REQ-009, REQ-010 and REQ-011](REQUIREMENTS.md) and [REQ-023](REQUIREMENTS.md#annual-inflation).

The original Spanish methodology, version 1.0 dated 2026-12-28, is preserved without modification as [Markdown](evidence/previous-package/METODOLOGIA.md) and [PDF](evidence/previous-package/METODOLOGIA.pdf). These are historical source artifacts from the pre-extension package, using the earlier required-current-amount orientation. The current English interface reports retained value instead.

## 1. Objective, scope and units

The CLI estimates the value retained by an unchanged nominal amount for every requested calendar year from a selected base year (1975 or later; default 2008) through the requested final year (no later than the current year). The default amount is EUR 1,000. For base years before 1999, the user-entered euro amount is a presentation convention: its nominal peseta equivalent is `EUR × 166.386`, the irrevocable conversion rate at the euro's introduction in Spain. This is not a historical floating exchange rate, purchasing-power parity conversion, or a claim that euros circulated in 1975. The program does not project future years.

The monetary geography is Spain through 1998 and the euro area from 1999 (the euro became the monetary unit then; physical euro notes and coins came later). Neither regime represents the whole European Union. There is no single measure of inflation valid for every purpose. Consumer-basket purchasing power, external currency value, financing costs and asset purchasing power are distinct concepts.

The primary model measures monetary expansion per unit of real output under a constant-velocity assumption. Separate comparisons use Spanish national CPI (`cpi-es`), Spanish and euro-area HICP, national-accounts deflators and uncorrected growth in the monetary measure. HICP and CPI are different series, and pre-availability HICP is not filled using CPI. No average or arbitrary weighted mixture of these models is calculated. M3/real GDP is a theoretical scenario, not observed consumer inflation, and divergences from CPI/HICP are not evidence that statistical agencies misstate inflation. All inputs are institutional series; GDP volume measures themselves depend in part on price statistics.

## 2. Chain-linking and retained-value formulas

Start with the quantity identity `M × V = P × Q`, where M is money, V velocity, Q real output and P its implied price level. Rearrangement gives `P = (M × V) / Q`. The monetary scenario sets relative velocity changes to 1; this is a modelling assumption, not an empirical finding. Changes in liquidity preference and velocity can weaken the relationship between monetary growth and inflation; the literature finds stronger evidence over longer horizons. [1, 2]

For cross-regime runs, for each year t beyond the chosen base year b, let `R(k,t) = X_(k,t) / X_(k,t-1)` be the growth factor of the *same* source series k and use the weights in Section 3:

- `f_(model,t) = product_k[R(k,t) ^ w_(model,k,t)]` = annual cost factor.
- `F_(model,b) = 1` and `F_(model,t) = F_(model,t-1) × f_(model,t)` = cumulative cost factor.
- `D_(model,t) = 1 / F_(model,t)` = retained-value factor.
- `A_t = A_b / F_(model,t)` = retained value in base-year euros.
- `I_t = 100 / F_(model,t)` = retained-value index, base year 100.
- `annual_change_pct = 100 × (A_t / A_(t-1) - 1)`.
- `annual_inflation_pct = 100 × (F_(model,t) / F_(model,t-1) - 1)`.
- `cumulative_change_pct = 100 × (A_t / A_b - 1)`.
- `model_value_loss_pct = 100 × (1 - A_t / A_b)` = positive for depreciation, negative for appreciation.

This quantity is the value of the original unchanged nominal amount, **not** the amount needed in year t to maintain purchasing power, which would instead be `A_b × F_(model,t)`. A 1% annual loss of value compounds EUR 1,000 into EUR 990 and then EUR 980.10. A 1% annual cost increase instead leaves `1000/1.01 = 990.099...` for the first year. The base amount and index retain their nominal values in the base year; the annual change there is undefined and cumulative change is zero. Intermediate factors are not rounded.

Annual inflation uses the selected model's unrounded cumulative cost factors for two consecutive calendar years. A positive rate means costs rose and a negative rate means they fell. The rate is undefined in the base year and whenever either factor is missing. The companion metadata records the formula in `annual_inflation_definition`.

For `monetary`, the rate reflects M3 growth relative to real GDP growth. For `gross-m3`, it measures M3 growth alone. For `cpi-es`, it matches the annual change in the Spanish national CPI (`cpi_es_change_pct`) when both rates are available.

### Stabila conversion

**One Stabila (STB, symbol S̅) represents the modelled value of one euro in 2000.** This annual reference unit fixes the comparison year independently of the download settings. See [REQ-014 through REQ-016](REQUIREMENTS.md) and [DEC-006](decisions/DEC-006/DEC-006.md).

Let `I_t` be the retained-value index in `monetary_index_base100` for year t. The annual quote `Q_t` gives the number of euros in year t equivalent to one STB. Here the subscripted quote is distinct from real output Q in the quantity identity.

| Quantity | Calculation | Unit |
| --- | --- | --- |
| Annual quote | `Q_t = I_2000 / I_t` | EUR per STB |
| Monetary annual inflation when both quotes exist | `100 × (Q_t / Q_(t-1) - 1)` | % |
| Value of a nominal euro amount | `STB = EUR_t / Q_t = EUR_t × I_t / I_2000` | STB |
| Nominal amount for a fixed value | `EUR_t = STB × Q_t = STB × I_2000 / I_t` | EUR in year t |

Use both indices from the same `data/depreciation.csv` snapshot and check its companion metadata for coverage and revisions. The download amount never enters the index. Changing the download base year leaves the ratio unchanged when both years remain available and the same observations and monetary links apply. Rebasing then multiplies both indices by the same positive factor, which cancels in the ratio. Export precision can cause small differences between runs. Use all available digits and round only the final displayed result.

Both indices must be finite and strictly positive. If the 2000 index is missing or invalid, all quotes and conversions are unavailable. If only the target year's index is unusable, its quote and both conversions are unavailable. Preserve gaps, including those caused by missing links across regimes. Never interpolate, carry forward a quote or substitute another model.

In 2000, `Q_2000 = 1` exactly, so EUR 1,000 equals 1,000 STB. In the [annual example](../README.md#annual-stabila-values), `Q_2025 = 11.09267076 / 4.328912334 ≈ 2.56246140` EUR per STB. In 2025, EUR 1,000 therefore represents about **390.25 STB**, while **1,000 STB** requires about **EUR 2,562.46**. For years before 1999, the euro amounts follow the peseta convention in Section 1.

A price stays constant in STB when its nominal euro price changes in proportion to `Q_t`. For positive prices `P_a` and `P_b` in euros, the percentage change in STB is `100 × ((P_b / Q_b) / (P_a / Q_a) − 1)`. A rise in STB indicates that the item became more expensive relative to the monetary benchmark. Converting two prices from the same year preserves their ratio because both are divided by the same quote. The benchmark inherits the constant-velocity assumption and the change in monetary geography. It cannot guarantee a fixed shopping basket or measure a household's cost of living.

### Linking the Spanish and euro-area regimes

- Through 1998: calculate the annual monetary cost factor as Spanish M3-stock growth divided by Spanish real GDP growth. Monetary stocks are averages of 12 monthly observations; GDP is annual.
- From 1999: calculate each annual monetary cost factor as euro-area adjusted-M3-index growth divided by euro-area real GDP growth, including the 1998-to-1999 comparison entirely within euro-area data.
- A cross-regime run must request both Spanish observations through 1998 and modern observations from 1998 onward. For example, `F_1999 = F_1998 × (M3_EA_1999/M3_EA_1998) / (GDP_real_EA_1999/GDP_real_EA_1998)`. It never divides a euro-area stock by a Spanish stock, or a stock level by an index level.
- The GDP deflator follows the same geographical transition: Spanish nominal and real GDP through 1998, euro-area GDP relative to its own 1998 overlap from 1999. The consumption deflator is geographically Spanish throughout, but uses the historical World Bank consumption series through 1998 then Eurostat Spanish consumption growth from its own 1998 observation. Gross M3 links Spanish stock growth and euro-area adjusted-index growth analogously.
- The Spain national CPI model uses only the Spanish CPI series. The HICP models use only actual corresponding HICP observations. The application queries HICP no earlier than 1996 and rejects selection of an HICP model with a base year before 1996; even after that date, actual base-year observations are required.
- A model requiring a missing annual link across this chain remains unresolved; later complete observations cannot bridge that missing annual link by inventing a rate.

The resulting chained index is a scenario across two distinct monetary regimes and statistical definitions, not a continuous measured Spanish M3 stock over the whole period. For complete periods entirely within a single source regime, adjacent-year ratios telescope to the same `X_t / X_b` factor used by the earlier calculation. Therefore complete euro-era retained values have the same formula as the earlier English retained-value script. For a selected range entirely before or entirely from 1999, the program can directly compare a later available observation to its own base-year observation even if an intermediate annual observation is missing. Its year-on-year change is still unavailable across that gap. This does not invent an intervening annual estimate. For a selected range crossing 1999, all model comparisons instead require each actual growth link, including models such as national CPI that keep the same input series; it does not bridge an absent overlap or intermediate link.

### Why observed velocity is a diagnostic

If `V = nominal GDP / M3`, substituting V cancels money and gives `P = nominal GDP / real GDP` (when units and scope are consistent). This is an implicit GDP deflator, not independent evidence. The approximate turnover and implied velocity factor remain diagnostics only, not additional terms in the monetary estimate.

## 3. Exact model weights

For the **cost factor**, +1 means direct proportionality to source growth and -1 means inverse proportionality. For the **retained-value factor**, all nonzero exponents have the opposite sign. These are elasticities, not expenditure shares or percentages; all omitted exponents are zero. In logarithms, `ln(f) = sum_k[w_k × ln(R(k,t))]`.

| CLI model | Sources through 1998 (cost exponents) | Sources from 1999 (cost exponents) |
| --- | --- | --- |
| `monetary` (default) | `m3_stock_es` +1, `real_gdp_es` -1 | `m3_index` +1, `real_gdp_ea` -1 |
| `gross-m3` | `m3_stock_es` +1 | `m3_index` +1 |
| `gdp-deflator-ea` | `nominal_gdp_es` +1, `real_gdp_es` -1 | `nominal_gdp_ea` +1, `real_gdp_ea` -1 |
| `consumption-deflator` | `nominal_consumption_es_historical` +1, `real_consumption_es_historical` -1 | `nominal_consumption_es` +1, `real_consumption_es` -1 |
| `cpi-es` | `cpi_es` +1 | `cpi_es` +1 |
| `hicp-es` | `hicp_es` +1, if available | `hicp_es` +1 |
| `hicp-ea` | `hicp_ea` +1, if available | `hicp_ea` +1 |

For a base year or intermediate year without observations, a genuine HICP comparison must stay unavailable rather than substitute the national CPI. It is not a valid complete-base-period retained-value estimate if the underlying HICP series does not cover that interval.

### Diagnostics

- `monetary_vs_hicp_difference_pct = 100 × (D_(monetary,t) / D_(hicp-es,t) - 1)`: percentage difference in retained values, not percentage points.
- `approx_m3_velocity = nominal GDP / annual-average M3 stock` when compatible units and scope permit. Historical nominal GDP from WDI is retrospectively expressed in EUR; divide annual-average historical M3 (pesetas) by 166.386 to compute a comparable EUR stock. Modern nominal GDP and modern M3 stock are both in millions of EUR. No cross-area turnover ratio is used. Even well-defined turnover levels may jump at the geography change, and their units and concepts are not identical measures of transaction velocity. This flow-to-stock ratio approximates annual turnover, not an observed transaction frequency.
- `implied_velocity_index_base100 = 100 × F_(gdp-deflator-ea,t) / F_(monetary,t)`, where F denotes cost factors. This follows algebraically when factors are available and is not independent validation.
- Each source's annual variation, when both consecutive values exist, is `100 × (X_(k,t)/X_(k,t-1)-1)`.

## 4. Data sources: exact definitions and rationale

These are the eight modern series retained by the application. Weights below refer to the cost factors; retained-value exponents have opposite signs. HICP and GDP series use euro-area geography `EA` (changing composition), not fixed-membership EA20 or EA21 and not the European Union. The ECB's corresponding geography is `U2`. Membership changes may still produce coverage effects, even with official linked series.

### 4.1 Adjusted M3 index of notional stocks — ECB

- **Identifier:** `m3_index`
- **Provider:** European Central Bank (ECB; BCE in the application's original Spanish output), Balance Sheet Items (BSI) statistics of monetary financial institutions.
- **Series:** `BSI.M.U2.Y.V.M30.X.I.U2.2300.Z01.E`.
- **Frequency, coverage and unit:** monthly adjusted index (not millions of euros), euro area of changing composition, seasonally and working-day adjusted as indicated by key `Y`. [3, 4]
- **Weight:** +1 in `monetary` and `gross-m3`; zero elsewhere.

M3 is a broad monetary aggregate: M1 (currency and overnight deposits), other liquid deposits included in M2, and certain short-term marketable monetary instruments. It is not the ECB balance sheet or all financial wealth. Commercial banks create and destroy deposits through lending and loan repayment, among other mechanisms, so M3 is conceptually broader than the monetary base. [3]

**Rationale:** M3 approximates liquid monetary means available throughout the euro economy rather than only physical currency. The index of adjusted notional stocks is used instead of a raw outstanding-stock growth rate: the ECB calculates transaction changes excluding reclassifications, revaluations and other non-transaction adjustments, reducing artificial jumps in the historical series. [4, 5]

**Limitations:** not all this money is spent or distributed equally, and monetary growth may reflect changing liquidity preferences. M3 alone is not annual inflation. All 12 observations are required and averaged arithmetically, rather than comparing December with December. ECB conventions for averaging adjusted indices may differ, including half-weighted endpoints in particular calculations. This project uses its own replicable simple mean, not an exact reproduction of all published ECB rates.

### 4.2 Real GDP of the euro area — Eurostat

- **Identifier:** `real_gdp_ea`
- **Dataset:** `nama_10_gdp`
- **Filters:** `freq=A`, `unit=CLV_I20`, `na_item=B1GQ`, `geo=EA`.
- **Frequency and unit:** annual GDP at market prices, chain-linked volume index, 2020=100. [6, 7]
- **Weight:** -1 in `monetary` and `gdp-deflator-ea`; zero elsewhere.

**Rationale:** if real output grows, a given increase in monetary supply does not necessarily create the same price pressure as it would under unchanged production. Using a real volume index avoids incorrectly subtracting nominal growth, which includes price increases.

**Limitations:** GDP does not measure accumulated wealth or all asset transactions, and it is subject to revisions. Real-volume estimates depend on deflation methods. The changing composition of `EA` is selected to correspond to ECB `U2`. Membership changes may nevertheless cause coverage effects and breaks. Source observation flags are preserved, and other geographical definitions such as EA20, EA21 or EU27 are not silently substituted.

### 4.3 Outstanding euro-area M3 stock — ECB

- **Identifier:** `m3_stock`
- **Series:** `BSI.M.U2.Y.V.M30.X.1.U2.2300.Z01.E`.
- **Frequency and unit:** month-end outstanding amounts in millions of euros, averaged over each complete 12-month year. [3, 4]
- **Weight:** 0 in all models.

**Rationale:** allows an approximate money velocity to be calculated as annual nominal GDP divided by the annual average M3 stock. This is a ratio of an annual flow to an average stock, not an observed frequency of all transactions. It helps reveal why the assumption of constant velocity may not hold.

**Limitations:** raw stocks can jump due to euro-area expansion, valuation or classification changes. The stock is not a silent substitute for the adjusted M3 index in Section 4.1. The calculated ratio is a diagnostic only, not another depreciation measure.

### 4.4 Nominal GDP of the euro area — Eurostat

- **Identifier:** `nominal_gdp_ea`
- **Dataset:** `nama_10_gdp`
- **Filters:** `freq=A`, `unit=CP_MEUR`, `na_item=B1GQ`, `geo=EA`.
- **Frequency and unit:** annual GDP at current prices, millions of euros. [6, 7]
- **Weight:** +1 in `gdp-deflator-ea`; zero elsewhere.

**Rationale:** dividing relative nominal GDP by relative real GDP yields the implied GDP deflator. Nominal GDP is also the numerator of the approximate M3 velocity diagnostic. The GDP deflator covers prices of domestic final output, not exclusively goods and services purchased by households.

**Limitations:** this is not a fixed consumption basket; composition changes and the data can be revised. Combining adjusted-index implied velocity with M3/real GDP reproduces the GDP deflator by construction.

### 4.5 All-items HICP for Spain — Eurostat

- **Identifier:** `hicp_es`
- **Dataset:** `prc_hicp_ainr`
- **Filters:** `freq=A`, `unit=INX_A_AVG`, `coicop18=TOTAL`, `geo=ES`.
- **Frequency and unit:** annual average index; reference 2025=100. [8, 9]
- **Weight:** +1 in `hicp-es`; zero elsewhere.

**Rationale:** harmonised consumer-price methodology makes Spain and the euro area comparable. The Spanish HICP is a direct price-based contrast to monetary expansion. It uses the same family of data as the euro-area HICP rather than Spain's national CPI, so it is not automatically interchangeable with the general national CPI of INE.

**Limitations:** HICP is not a personal cost-of-living measure and does not track asset purchasing power, such as ownership of housing. Weights change and quality characteristics are adjusted. HICP is not intended to measure total economic well-being; the project does not assume a directional bias. [9, 10]

### 4.6 All-items HICP for the euro area — Eurostat

- **Identifier:** `hicp_ea`
- **Dataset:** `prc_hicp_ainr`
- **Filters:** `freq=A`, `unit=INX_A_AVG`, `coicop18=TOTAL`, `geo=EA`.
- **Frequency and unit:** annual average index; reference 2025=100. [8, 9]
- **Weight:** +1 in `hicp-ea`; zero elsewhere.

**Rationale:** measures price trends across countries sharing the currency and gives context for differing inflation in Spain and the euro area. It is neither substituted for nor added to Spanish HICP.

**Limitations:** the aggregate does not reflect the spending weights of a particular Spanish household; changes in euro-area membership must be considered over long periods.

### 4.7 Nominal final consumption of households and NPISH in Spain — Eurostat

- **Identifier:** `nominal_consumption_es`
- **Dataset:** `nama_10_gdp`
- **Filters:** `freq=A`, `unit=CP_MEUR`, `na_item=P31_S14_S15`, `geo=ES`.
- **Frequency and unit:** annual final consumption expenditure of households and non-profit institutions serving households (NPISH), in millions of current euros. [6, 11]
- **Weight:** +1 in `consumption-deflator`; zero elsewhere.

**Rationale:** provides an alternative route to approximate implicit private-consumption prices using national accounts, rather than only the HICP adjustment. Its coverage follows national-accounts definitions, not only the monetary expenditure of a CPI basket.

**Limitations:** total nominal expenditure must be adjusted for volume to estimate price change. Its growth alone also reflects greater quantities purchased, changes in composition and population. It does not represent a fixed basket of 2008 quantities in each year.

### 4.8 Real final consumption of households and NPISH in Spain — Eurostat

- **Identifier:** `real_consumption_es`
- **Dataset:** `nama_10_gdp`
- **Filters:** `freq=A`, `unit=CLV_I20`, `na_item=P31_S14_S15`, `geo=ES`.
- **Frequency and unit:** annual chain-linked volume index, 2020=100. [6, 11]
- **Weight:** -1 in `consumption-deflator`; zero elsewhere.

**Rationale:** removes quantity changes from expenditure growth to construct an implicit private-consumption price index: `(nominal_consumption_es_t / nominal_consumption_es_b) / (real_consumption_es_t / real_consumption_es_b)`.

**Limitations:** price-index information contributes to the construction of real volumes, so this comparison is not wholly independent of the official price statistics. It may be revised, and does not exclusively represent the monetary consumption of an individual household.


### 4.9 Historical Spanish sources

For dates through 1998, the historical monetary measure is Spanish domestic broad money (M3), not a transaction-adjusted euro-area index. National accounts are drawn from the World Bank World Development Indicators (WDI), using national currency nominal and constant-price measures. These data are national historical inputs, not reconstructed euro-area data.

| Source identifier | Series / provider | Frequency, unit and coverage |
| --- | --- | --- |
| `m3_stock_es` | IMF International Financial Statistics via FRED, `MYAGM3ESM189N` | Monthly Spanish national-currency monetary stock, not seasonally adjusted, in pesetas (ESP); the provider series runs 1962–1998. Mean of all 12 months. |
| `real_gdp_es` | World Bank WDI, `NY.GDP.MKTP.KN` | Annual GDP, constant local currency units, 1960 onward. |
| `nominal_gdp_es` | World Bank WDI, `NY.GDP.MKTP.CN` | Annual GDP, current local currency units, 1960 onward. |
| `nominal_consumption_es_historical` | World Bank WDI, `NE.CON.PRVT.CN` | Annual household and NPISH final consumption, current local currency units. |
| `real_consumption_es_historical` | World Bank WDI, `NE.CON.PRVT.KN` | Annual household and NPISH final consumption, constant local currency units. |
| `cpi_es` | World Bank WDI, `FP.CPI.TOTL` (IMF IFS) | Annual Spanish national consumer price index (2010=100); 1960 onward, when published. |

**Historical M3:** the [FRED series page](https://fred.stlouisfed.org/series/MYAGM3ESM189N) identifies the IMF series in original Spanish currency. [19] P. Martín-Aceña (2018), Banco de España Working Paper 1806, *Money in Spain: New Historical Statistics, 1830–1998*, corroborates the the historical Spanish M3 concept; these published reconstructions are not a second series added to the calculation. [22] Historical M3 levels are not transaction-adjusted like the ECB's adjusted notional stock index. They may reflect statistical reclassifications or valuation adjustments, so the two regimes must not be interpreted as statistically identical. Broad money can grow for reasons other than spending or future prices.

**Historical WDI:** constant-price GDP/consumption remove measured volume changes in the corresponding ratios, while nominal GDP/consumption provide the numerators for their deflators. The World Bank [conversion guidance](https://datahelpdesk.worldbank.org/knowledgebase/articles/114964-what-are-the-conversion-rates-from-european-moneta) confirms retrospective euro conversion of national-currency data for former EMU currencies at fixed rates, including Spain's 166.386 ESP/EUR. [20] A growth ratio within one source series is unaffected by a constant multiplier. No comparison divides Spanish WDI levels by Eurostat levels or country-level stocks by euro-area levels. Historical chain links rely upon source comparability through time, which is not guaranteed by a constant currency conversion. National-accounts definitions, consumption coverage, real-volume methodology and revisions can differ across publications.

**Spanish CPI:** this is a distinct national CPI series used across the available requested interval, not a reconstruction of historical HICP. It remains a general consumer price measure with changing weights and scope, not an individual household's fixed basket. Comparisons before documented HICP availability are therefore limited to the available distinct price measures and deflators.

The historical source selectors, implemented in [`lib/historical_sources.py`](../lib/historical_sources.py), are used only for the applicable periods; source availability is established from actual annual observations, not the broad provider coverage date. The exact upstream series metadata links and request parameters are listed below.


## 5. Variables deliberately excluded from the principal model

- **M1, M2 and the monetary base:** monetary aggregates overlap; adding M1 or M2 to M3 would double count. Separate models could use a single alternative aggregate; M3 is used here as a broad liquidity measure.
- **ECB policy rates and Euribor:** measure financing and remuneration conditions, not direct depreciation of currency held as cash. Real interest rates adjust nominal rates for inflation over the period. Interest is not added to a cash-value adjustment. Sources: ECB key interest rates [12], European Money Markets Institute (EMMI) for Euribor.
- **Nominal and real effective exchange rates of the euro:** measure external currency value and relative competitiveness against a basket of currencies and trading-partner prices. They matter if the amount is intended for foreign consumption. Import prices may already feed into Spanish consumer prices; exchange-rate movements are not added to the entire Spanish basket. Source: ECB [13].
- **Housing, gold and stock indices:** asset prices, not universal consumption measures. They can support separate indices of asset purchasing power, each with its own quantities and sources. House purchases and rents must not both be counted as the same expenditure; real-estate portal listings are asking prices, not necessarily transaction prices.
- **Global M3:** combines aggregates with dissimilar currencies, definitions and coverage; it is not a direct measure of euros used in Spain.
- **Private-sector price studies:** an independent consumer basket could use OCU supermarket studies, rental listings (asking prices, not transactions), utility bills and historical retail prices. This project does not invent annual series or chain together incompatible surveys. [14, 15]

### Possible future independent price basket (not implemented)

To estimate an alternative cost of living with market prices, define comparable quantities `q_(i,b)` of each item i in 2008 and observed comparable prices `p_(i,t)` in each year. The fixed-quantity basket index is:

- `C_t = 100 × sum_i(q_(i,b) × p_(i,t)) / sum_i(q_(i,b) × p_(i,b))`.
- Equivalent retained value: `A_b × 100 / C_t`; purchasing-power-preserving current amount: `A_b × C_t / 100`.
- Base-year expenditure weight: `w_i = q_(i,b) × p_(i,b) / sum_j(q_(j,b) × p_(j,b))`. Such weights sum to 1 (100%) and are based on actual base expenditure.

Changes of format, quality and coverage would need documentation. Quantities or expenditure shares could come from real budgets or a historical survey, with private and institutional sources cross-checked. [14, 15, 16]

A valid basket requires comparable prices throughout the period. This project has not verified a universal private price series spanning 2008–2026. A future valid basket should be published as a separate pricing model alongside the monetary scenario, not merged into it with arbitrary percentage weights.


## 6. Retrieval, normalisation, coverage and error handling

**ECB:** SDMX REST API, base `https://data-api.ecb.europa.eu/service/data/BSI/`. Append the key without the `BSI.` prefix, and parameters `startPeriod=YYYY-01`, `endPeriod=YYYY-12`, `format=csvdata`. The parser reads `TIME_PERIOD` and `OBS_VALUE`, plus `KEY` and `OBS_STATUS` when supplied. Monthly periods must follow `YYYY-MM`. Duplicate valid observations, unexpected series keys when supplied, and non-positive values are rejected. [4, 5, 17]

**Eurostat:** Statistics 1.0 API (JSON-stat 2.0), base `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/`. Append the dataset and filters from the individual profiles, plus `sinceTimePeriod=YYYY`, `untilTimePeriod=YYYY`, `lang=EN`. Values are read at the corresponding time position, retaining missing observations and observation flags (`status`). The parser checks that the response contains one annual series. [7, 8, 18]

### Exact URLs used for the retained 2008–2026 snapshot

These are the URLs from the original metadata, not necessarily the most recent API endpoints or data definitions. They are provided for provenance and are not newly executed in this documentation migration.

| Source identifier | Request URL |
| --- | --- |
| `m3_index` | <https://data-api.ecb.europa.eu/service/data/BSI/M.U2.Y.V.M30.X.I.U2.2300.Z01.E?startPeriod=2008-01&endPeriod=2026-12&format=csvdata> |
| `real_gdp_ea` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?lang=EN&freq=A&unit=CLV_I20&na_item=B1GQ&geo=EA&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `m3_stock` | <https://data-api.ecb.europa.eu/service/data/BSI/M.U2.Y.V.M30.X.1.U2.2300.Z01.E?startPeriod=2008-01&endPeriod=2026-12&format=csvdata> |
| `nominal_gdp_ea` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?lang=EN&freq=A&unit=CP_MEUR&na_item=B1GQ&geo=EA&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `hicp_es` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_ainr?lang=EN&freq=A&unit=INX_A_AVG&coicop18=TOTAL&geo=ES&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `hicp_ea` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_ainr?lang=EN&freq=A&unit=INX_A_AVG&coicop18=TOTAL&geo=EA&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `nominal_consumption_es` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?lang=EN&freq=A&unit=CP_MEUR&na_item=P31_S14_S15&geo=ES&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `real_consumption_es` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?lang=EN&freq=A&unit=CLV_I20&na_item=P31_S14_S15&geo=ES&sinceTimePeriod=2008&untilTimePeriod=2026> |


### Historical request endpoints

- IMF via FRED CSV: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=MYAGM3ESM189N&cosd=1975-01-01&coed=1998-12-01` for the full historical segment in a 1975–1998 run. Actual dates follow the requested historical segment.
- WDI Statistics API: `https://api.worldbank.org/v2/country/ESP/indicator/{id}?date=1975%3A1998&format=json&per_page=1000&source=2` with the exact source series codes from Section 4.9 and the requested historical interval. CPI is requested over the entire selected interval because it does not switch regimes.
- For runs crossing 1999, the modern ECB and Eurostat requests include 1998 observations for linking. The historical national accounts and M3 request ends at 1998. Actual source coverage and valid years are reported in the metadata.

FRED CSV dates identify the reference month (first-of-month labels); source status flags are not included in this format. WDI annual observations are identified by indicator and Spain's ISO3 code ESP, and observation status is preserved when supplied. HICP source requests begin at the later of the user's base year and 1996, to avoid deliberately querying pre-coverage years. All source ratios are dimensionless. Relative currency-denominated series may use different physical scale conventions (units versus millions, current or constant reference prices) but ratios always use consistent units within their own series. Monthly ECB and FRED series require 12 valid months for the relevant annual mean. All annual rows are emitted; no partial annual mean or zero filling is used.

A required source failure is explicit; comparison-source failures produce availability warnings unless strict validation rejects them. A missing required selected-model source or base-year observation terminates the run without writing a new table. Missing subsequent required annual observations leave the model unavailable according to the calculation rules in Section 2; no future projections, interpolation or cross-area stock division are performed. `--strict` additionally rejects failed applicable comparison sources or missing complete historical years of the selected model. The older offline cache lacks national CPI; for legacy modern-only offline replay CPI is an optional additional comparison unless selected as the primary model. Incomplete current-year data are reported as pending when necessary. Source observation flags are retained, but source revisions and limitations may exist even without flags.

### Cache and traceability

A valid response is stored with its exact query URL, UTC capture timestamp and SHA-256 digest. A new online run retrieves the source data again. With `--offline`, the application reads an existing cache corresponding to the exact source query interval and checks the stored URL and digest. Online failures do not silently fall back to stale responses. The sidecar `*.metadata.json` records sources, valid years, dates, digests, application version, exponents, monetary regimes and warnings to allow historical reproduction even after source revisions.

### Historical verification and retained evidence

The original Spanish methodology records a successful 2026-12-28 network capture of the eight modern series for 2008–2026. The retained metadata reports source capture times around 09:25–09:26 UTC. That snapshot contains 18 complete years (2008–2025) and a pending 2026 row, with ten monthly observations for each of the two modern M3 series. The result is a project calculation using official statistical inputs, not official published inflation. The original captured CSV uses the earlier required-current-amount formula, not the current retained-value convention.

The original snapshot remains unchanged in [examples/reference/](../examples/reference/):

- [Original results CSV](../examples/reference/depreciacion_2008_2026.csv).
- [Original results metadata](../examples/reference/depreciacion_2008_2026.csv.metadata.json) identifying application version `1.0.0` and original cache path strings.
- [Unmodified cache responses and receipts](../examples/reference/cache/) for all eight exact source queries.

The legacy snapshot does not contain 1975–1998 historical inputs or Spanish national CPI. It cannot alone substantiate a complete result for the historical extension. A live historical source adapter check retrieved all six exact descriptors (HTTP 200): 288/288 monthly M3 observations for January 1975–December 1998, 24/24 annual years for each of the four WDI GDP and consumption series in 1975–1998, and 51/52 national CPI years for 1975–2026 (1975–2025 available, 2026 missing). In addition, the actual CLI completed a live 1975–1998 run with eight source responses, 24 complete monetary rows and no warnings; the resulting capture is preserved at [examples/historical_reference/](../examples/historical_reference/). All six Eurostat 1998–1999 bridge queries yielded both years. A subsequent [live 1975–2026 verification](DEVELOPMENT.md#ecb-bridge-verification) confirmed both ECB M3 series for every month of 1998 and 1999 and checked the monetary transition against the annual means. The older snapshot date and its incomplete 2026 row are not claims about current euro-area source availability.

## 7. Results data dictionary

| Field | Definition |
| --- | --- |
| `year` | Calendar year. |
| `equivalent_amount_eur` | Original nominal amount's model-estimated retained value in base-year euros. |
| `annual_change_pct` | Change in retained value from the immediately preceding year; unavailable if either amount is unavailable. |
| `annual_inflation_pct` | Percentage change in the selected model's cost from the immediately preceding year. |
| `cumulative_change_pct` | Change in retained value from the base amount. |
| `model_value_loss_pct` | `100 × (1 − retained_amount/base_amount)`; negative means appreciation. |
| `model_index_base100` | Selected retained-value factor × 100. |
| `model`, `indices_used` | Model and applicable retained-value exponents for the year. |
| `data_status`, `model_flags` | Availability/revision state and source observation flags. |
| `monetary_area`, `monetary_regime`, `currency` | Active monetary geography, historical regime and currency. |
| `money_supply`, `real_gdp`, `money_supply_source`, `real_gdp_source`, `money_supply_unit`, `real_gdp_unit` | Active monetary sources and their identifiers; units and definitions depend on source, so levels across regimes are not comparable. |
| `m3_months_available`, `m3_stock_months_available` | Availability counts for active-regime monetary measure and stock; both use the same national stock before 1999. Each relevant annual mean requires twelve. |
| `m3_es_stock_months_available`, `m3_ea_index_months_available`, `m3_ea_stock_months_available` | Separate source-specific month counts; include overlap observations when requested. |
| Source keys in Section 4, with `_change_pct` and `_flag` | Raw source level/annual-average monthly observation, consecutive same-source annual change, and flags. |
| `monetary_amount_eur`, `gross_m3_amount_eur`, `gdp_deflator_ea_amount_eur`, `consumption_deflator_es_amount_eur`, `cpi_es_amount_eur`, `hicp_es_amount_eur`, `hicp_ea_amount_eur` | Retained-value estimate for each separate model. The GDP-deflator column includes the Spanish predecessor in historical runs. |
| Corresponding `*_index_base100` | Retained-value base-100 model indices. |
| `monetary_vs_hicp_difference_pct` | Relative retained-value difference against Spanish HICP, not percentage points. |
| `approx_m3_velocity`, `approx_m3_velocity_status` | Approximate turnover in compatible units and the diagnostic availability/interpretation status. |
| `implied_velocity_index_base100` | 100 × GDP deflator cost factor / monetary cost factor; diagnostic identity, not independent validation. |
| `sources_with_data` | Source keys with an annual observation. |

States are `pending`, `provisional_or_flagged`, `published_with_flag`, and `published_subject_to_revision`. Availability/revision states are application labels rather than the providers' final judgement; consult the source flags before making conclusions on series quality. Missing numeric values are represented by empty CSV cells or JSON `null`; absent flag strings remain empty. CSV uses a semicolon separator, technical English headers, UTF-8 with BOM, and optional comma-decimal formatting. Calculations use floating-point precision without intermediate rounding; CSV serialisation uses 10 significant digits.


## 8. References and technical documentation

References [1–18] are reproduced from the original methodology dated 2026-12-28; [19–22] identify additional historical data sources. Definitions, technical choices and historical citations can be traced through these URLs. They are retained for evidence; links and publication contents have not been independently rechecked in this migration.

[1] ECB, *Money and inflation*, 25 September 2023. Long-run association of money, output and prices. <https://www.ecb.europa.eu/press/key/date/2023/html/ecb.sp230925_1~7ad8ef22e2.en.html>

[2] ECB, Working Paper 2940, *The quantity theory of money, 1870–2020*. Quantity equation and velocity changes. <https://www.ecb.europa.eu/pub/pdf/annex/ecb.wp.2940.en.pdf>

[3] ECB, monetary aggregates, definitions of M1, M2 and M3. <https://www.ecb.europa.eu/stats/money_credit_banking/monetary_aggregates/html/index.en.html>

[4] ECB, Working Paper 2600, appendix, Table B1, printed p. 39: series keys for the index of notional stocks and M3 outstanding amounts (copy hosted on EconStor). <https://www.econstor.eu/bitstream/10419/246177/1/ecb.wp2600.pdf#page=41>

[5] ECB, *Data Portal Technical notes*, January 2026, pp. 3, 9–11. Euro-area composition, transaction adjustments, rates and averages. <https://data.ecb.europa.eu/sites/default/files/2026-01/ECB%20Data%20Portal%20Technical%20notes.pdf>

[6] Eurostat, annual national accounts, `nama_10_gdp`. <https://ec.europa.eu/eurostat/databrowser/view/nama_10_gdp/default/table>

[7] Eurostat, SDMX 2.1 guide: data structure of `NAMA_10_GDP`, B1GQ and CP_MEUR codes, and filters. <https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/sdmx2-1/data-query>

[8] Eurostat, annual HICP (ECOICOP v2 classification), `prc_hicp_ainr`. <https://ec.europa.eu/eurostat/web/products-datasets/-/prc_hicp_ainr>

[9] Eurostat, all-items HICP and harmonised inflation, `tec00118`. <https://ec.europa.eu/eurostat/databrowser/product/view/TEC00118>

[10] INE, frequently asked CPI questions: price indices, cost of living and individual price experience. <https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736176802&idp=1254735976607&menu=faq>

[11] Eurostat, final consumption expenditure of households and NPISH, volume (definition). <https://ec.europa.eu/eurostat/databrowser/product/page/teina021>

[12] ECB, history of key interest rates. <https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html>

[13] ECB, nominal and real effective exchange rates. <https://www.ecb.europa.eu/mopo/eaec/eer/html/index.en.html>

[14] OCU, supermarket study published 22 October 2008, basket methodology. <https://www.ocu.org/organizacion/prensa/notas-de-prensa/2008/es-posible-ahorrar-mas-de-1-500-euros-anuales-en-la-cesta-de-la-compra406294>

[15] OCU, supermarket study 2025 (the basket and price collection). <https://www.ocu.org/organizacion/prensa/notas-de-prensa/2025/supermercados240925>

[16] INE, Household Budget Survey, 2008: distribution of household expenditure. <https://www.ine.es/prensa/np579.pdf>

[17] ECB, API data-query documentation. <https://data.ecb.europa.eu/help/api/data>

[18] Eurostat, Statistics 1.0 API and JSON-stat documentation. <https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/api-statistics>

[19] Federal Reserve Bank of St. Louis (FRED), IMF International Financial Statistics, Spain M3 historical series. <https://fred.stlouisfed.org/series/MYAGM3ESM189N>

[20] World Bank, conversion rates from European monetary union national currencies to the euro. <https://datahelpdesk.worldbank.org/knowledgebase/articles/114964-what-are-the-conversion-rates-from-european-moneta>

[21] World Bank, Spain WDI indicator metadata: [GDP current LCU](https://data.worldbank.org/indicator/NY.GDP.MKTP.CN?locations=ES), [GDP constant LCU](https://data.worldbank.org/indicator/NY.GDP.MKTP.KN?locations=ES), [household and NPISH consumption current LCU](https://data.worldbank.org/indicator/NE.CON.PRVT.CN?locations=ES), [household and NPISH consumption constant LCU](https://data.worldbank.org/indicator/NE.CON.PRVT.KN?locations=ES), [consumer price index](https://data.worldbank.org/indicator/FP.CPI.TOTL?locations=ES).

[22] P. Martín-Aceña (2018), Banco de España Working Paper 1806, *Money in Spain: New Historical Statistics, 1830–1998*. Independent historical corroboration, not an automated program input. <https://www.bde.es/wbe/es/publicaciones/analisis-economico-investigacion/documentos-trabajo/money-spain--new-historical-statistics-18301998.html>
