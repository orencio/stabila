# Euro monetary value adjustment (base year 2008)

Technical methodology and data dictionary for application version `1.0.1+m0`. Related requirements: [REQ-002, REQ-003 and REQ-004](REQUIREMENTS.md).

This English document carries forward the methodology of the standalone package without changing the model or source-series definitions. The original Spanish methodology, version 1.0 dated 2026-12-28, is preserved without modification as [Markdown](evidence/previous-package/METODOLOGIA.md) and [PDF](evidence/previous-package/METODOLOGIA.pdf). These are historical source artifacts, not the current project documentation. Spanish CLI names and output identifiers have deliberately been retained for compatibility.

## 1. Objective and scope

The program estimates, for each year, the nominal amount equivalent to EUR 1,000 in 2008 under different definitions of the value of money. The monetary geography is the euro area (not the whole European Union), because Spain shares its currency and monetary policy. Spain is the principal geography for comparisons of consumer prices.

The project's main measure is an alternative index of monetary expansion per unit of real output. The program also estimates equivalent amounts using observed consumer-price inflation and national-accounts deflators. The user can choose any model through `--modelo`. There is no single measure of inflation valid for every purpose: the purchasing power of a basket, external currency value, financing costs and asset purchasing power are different concepts.

**Essential distinction:** the M3/real GDP model does not measure the observed price of a Spanish consumer basket. It is a theoretical monetary estimate conditional on the assumption of constant money velocity. It can be higher or lower than CPI/HICP. A difference between these models does not prove that official inflation is incorrect, nor does the project assume that official statistics are infallible. All automated inputs are institutional series; the alternative calculation is independent of the CPI adjustment formula, not of statistical institutions. Real GDP itself uses price and volume information.

Interpret the estimates according to the purpose:

- **Observed purchasing power:** Spanish Harmonised Index of Consumer Prices (HICP, Spanish IPCA), or the Spanish consumption deflator. A particular basket is best measured with comparable prices for that basket, not with a monetary-supply indicator.
- **Theoretical monetary depreciation:** euro-area M3/real GDP. This is the default model because of the project's stated focus on monetary expansion.
- **Other comparisons:** euro-area HICP, euro-area GDP deflator and uncorrected M3 growth. These allow comparison across scopes and assumptions; they are not statistical bounds and must not be added together.

## 2. Main monetary model and its basis

Start with the quantity identity of money: `M × V = P × Q`, where M is money, V is the velocity of money relative to the activity aggregate, P is its price level and Q is real output. Rearranging gives `P = (M × V) / Q`.

The monetary scenario fixes `V_t / V_b = 1` (where the default base year b is 2008), so changes in velocity are excluded from the estimated factor. This is not assumed to describe actual velocity in every year. Changes in money demand and velocity can weaken the contemporaneous link between monetary growth and inflation; the literature finds stronger evidence over longer horizons. [1, 2]

### Main formulas (any base year and amount)

- `M_t` = arithmetic mean of the 12 monthly adjusted M3 index observations in year t.
- `Y_t` = annual euro-area real GDP (chain-linked volume) index.
- `b` = base year (default 2008); `A_b` = base amount (default EUR 1,000).
- `F_t = (M_t / M_b) / (Y_t / Y_b)` = monetary factor.
- `I_t = 100 × F_t` = index rebased to 100 in year b.
- `A_t = A_b × F_t` = estimated equivalent nominal amount in year t.
- `Annual change_t = 100 × (A_t / A_(t-1) - 1)` = change in the required amount, not the inverse of that amount.
- `Cumulative change_t = 100 × (F_t - 1)` = change in the required amount relative to the base year.
- `D_t = 100 × (1 - 1 / F_t)` = estimated loss of value; positive for depreciation, negative for appreciation.

The nominal base amount remains unchanged in its own year. Annual change is undefined in the base year; cumulative change is zero. Annual rates are not added and intermediate factors are not rounded. The model accommodates monetary decreases and reports appreciation when the factor falls below one.

### Why observed velocity is not automatically included

If `V = nominal GDP / M3`, substituting V into the monetary identity cancels M. With consistent units and coverage, `P = nominal GDP / real GDP` is the GDP deflator, not a new independent estimate of prices. The program exposes an approximate velocity based on the M3 stock and an implied-velocity factor based on the adjusted M3 index as diagnostics only. Their weights in the monetary formula are zero. Constant velocity is an explicit scenario assumption, not an empirical finding.

## 3. Exact model weights and comparative formulas

Each model's factor is a product of normalised source values: `F_(model,t) = product_k[(X_(k,t) / X_(k,b)) ^ w_(model,k)]`. Here `X_(k,t)` is source k in year t, and `w_(model,k)` is its exponent. Equivalently, `ln(F) = sum_k[w_k × ln(X_(k,t) / X_(k,b))]` over the nonzero weights.

The exponents describe elasticities (logarithmic contributions): +1 means direct proportionality to the normalised variable; -1 means inverse proportionality; 0 means no direct role in the formula. These are not basket expenditure weights or arbitrary percentages. They need not sum to 100%.

| Source index | `monetario` (default) | `ipca-es` | `ipca-ea` | `deflactor-consumo` | `deflactor-pib-ea` | `m3-bruto` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `m3_indice` | +1 | 0 | 0 | 0 | 0 | +1 |
| `pib_real_ea` | -1 | 0 | 0 | 0 | -1 | 0 |
| `m3_saldo` | 0 | 0 | 0 | 0 | 0 | 0 |
| `pib_nominal_ea` | 0 | 0 | 0 | 0 | +1 | 0 |
| `ipca_es` | 0 | +1 | 0 | 0 | 0 | 0 |
| `ipca_ea` | 0 | 0 | +1 | 0 | 0 | 0 |
| `consumo_nominal_es` | 0 | 0 | 0 | +1 | 0 | 0 |
| `consumo_real_es` | 0 | 0 | 0 | -1 | 0 | 0 |

For clarity, let `R(k) = X_(k,t) / X_(k,b)` for the year being measured. The six selectable models are:

| CLI model | Factor | Interpretation |
| --- | --- | --- |
| `monetario` | `R(m3_indice) / R(pib_real_ea)` | Monetary scenario assuming constant velocity. |
| `ipca-es` | `R(ipca_es)` | Consumer prices in Spain. |
| `ipca-ea` | `R(ipca_ea)` | Consumer prices in the euro area. |
| `deflactor-consumo` | `R(consumo_nominal_es) / R(consumo_real_es)` | Implicit Spanish private-consumption price. |
| `deflactor-pib-ea` | `R(pib_nominal_ea) / R(pib_real_ea)` | Implicit euro-area final-output price. |
| `m3-bruto` | `R(m3_indice)` | Relative monetary dilution without correction for output growth; it uses the adjusted index, not the raw M3 stock. |

There is no weighted average of HICP and M3/real GDP. Money and prices can reflect some of the same economic processes. Adding these measures, or assigning arbitrary 50/50 weights without calibration, would yield a number with no clear interpretation. A single alternative basket index would require weights reflecting quantities or expenditure shares, not arbitrary percentages assigned to macroeconomic indicators.

All factors are normalised to the same base year before applying the exponents. The selected model supplies the general output columns; each available comparison model supplies its own equivalent amount (`A_b × F`) and index (`100 × F`). Metadata records all model exponents.

### Diagnostic formulas

- `diferencia_monetario_vs_ipca_pct = 100 × (F_(monetario,t) / F_(ipca-es,t) - 1)`. The comparison measures a relative difference in equivalent amounts, not percentage points.
- `velocidad_m3_aprox = pib_nominal_ea_t / m3_saldo_t`, where the denominator is the arithmetic mean of 12 month-end M3 stocks; both magnitudes are in millions of EUR. This is an approximate annual turnover ratio.
- `velocidad_implicita_indice_base100 = 100 × F_(deflactor-pib-ea,t) / F_(monetario,t)`. This follows algebraically from the adjusted M3 index and GDP factors and is not independent validation or another factor to apply.
- Each source's annual variation, when both consecutive annual values exist, is `100 × (X_(k,t) / X_(k,t-1) - 1)`.

## 4. Data sources: exact definitions and rationale

All series identifiers, keys and filters below are used by the application. HICP and GDP series use euro-area geography `EA` (changing composition), not fixed-membership EA20 or EA21 and not the European Union. The ECB's corresponding geography is `U2`. Membership changes may still produce coverage effects, even with official linked series.

### 4.1 Adjusted M3 index of notional stocks — ECB

- **Identifier:** `m3_indice`
- **Provider:** European Central Bank (ECB; BCE in the application's original Spanish output), Balance Sheet Items (BSI) statistics of monetary financial institutions.
- **Series:** `BSI.M.U2.Y.V.M30.X.I.U2.2300.Z01.E`.
- **Frequency, coverage and unit:** monthly adjusted index (not millions of euros), euro area of changing composition, seasonally and working-day adjusted as indicated by key `Y`. [3, 4]
- **Weight:** +1 in `monetario` and `m3-bruto`; zero elsewhere.

M3 is a broad monetary aggregate: M1 (currency and overnight deposits), other liquid deposits included in M2, and certain short-term marketable monetary instruments. It is not the ECB balance sheet or all financial wealth. Commercial banks create and destroy deposits through lending and loan repayment, among other mechanisms, so M3 is conceptually broader than the monetary base. [3]

**Rationale:** M3 approximates liquid monetary means available throughout the euro economy rather than only physical currency. The index of adjusted notional stocks is used instead of a raw outstanding-stock growth rate: the ECB calculates transaction changes excluding reclassifications, revaluations and other non-transaction adjustments, reducing artificial jumps in the historical series. [4, 5]

**Limitations:** not all this money is spent or distributed equally, and monetary growth may reflect changing liquidity preferences. M3 alone is not annual inflation. All 12 observations are required and averaged arithmetically, rather than comparing December with December. ECB conventions for averaging adjusted indices may differ, including half-weighted endpoints in particular calculations. This project uses its own replicable simple mean, not an exact reproduction of all published ECB rates.

### 4.2 Real GDP of the euro area — Eurostat

- **Identifier:** `pib_real_ea`
- **Dataset:** `nama_10_gdp`
- **Filters:** `freq=A`, `unit=CLV_I20`, `na_item=B1GQ`, `geo=EA`.
- **Frequency and unit:** annual GDP at market prices, chain-linked volume index, 2020=100. [6, 7]
- **Weight:** -1 in `monetario` and `deflactor-pib-ea`; zero elsewhere.

**Rationale:** if real output grows, a given increase in monetary supply does not necessarily create the same price pressure as it would under unchanged production. Using a real volume index avoids incorrectly subtracting nominal growth, which includes price increases.

**Limitations:** GDP does not measure accumulated wealth or all asset transactions, and it is subject to revisions. Real-volume estimates depend on deflation methods. The changing composition of `EA` is selected to correspond to ECB `U2`. Membership changes may nevertheless cause coverage effects and breaks. Source observation flags are preserved, and other geographical definitions such as EA20, EA21 or EU27 are not silently substituted.

### 4.3 Outstanding euro-area M3 stock — ECB

- **Identifier:** `m3_saldo`
- **Series:** `BSI.M.U2.Y.V.M30.X.1.U2.2300.Z01.E`.
- **Frequency and unit:** month-end outstanding amounts in millions of euros, averaged over each complete 12-month year. [3, 4]
- **Weight:** 0 in all models.

**Rationale:** allows an approximate money velocity to be calculated as annual nominal GDP divided by the annual average M3 stock. This is a ratio of an annual flow to an average stock, not an observed frequency of all transactions. It helps reveal why the assumption of constant velocity may not hold.

**Limitations:** raw stocks can jump due to euro-area expansion, valuation or classification changes. The stock is not a silent substitute for the adjusted M3 index in Section 4.1. The calculated ratio is a diagnostic only, not another depreciation measure.

### 4.4 Nominal GDP of the euro area — Eurostat

- **Identifier:** `pib_nominal_ea`
- **Dataset:** `nama_10_gdp`
- **Filters:** `freq=A`, `unit=CP_MEUR`, `na_item=B1GQ`, `geo=EA`.
- **Frequency and unit:** annual GDP at current prices, millions of euros. [6, 7]
- **Weight:** +1 in `deflactor-pib-ea`; zero elsewhere.

**Rationale:** dividing relative nominal GDP by relative real GDP yields the implied GDP deflator. Nominal GDP is also the numerator of the approximate M3 velocity diagnostic. The GDP deflator covers prices of domestic final output, not exclusively goods and services purchased by households.

**Limitations:** this is not a fixed consumption basket; composition changes and the data can be revised. Combining adjusted-index implied velocity with M3/real GDP reproduces the GDP deflator by construction.

### 4.5 All-items HICP for Spain — Eurostat

- **Identifier:** `ipca_es`
- **Dataset:** `prc_hicp_ainr`
- **Filters:** `freq=A`, `unit=INX_A_AVG`, `coicop18=TOTAL`, `geo=ES`.
- **Frequency and unit:** annual average index; reference 2025=100. [8, 9]
- **Weight:** +1 in `ipca-es`; zero elsewhere.

**Rationale:** harmonised consumer-price methodology makes Spain and the euro area comparable. The Spanish HICP is a direct price-based contrast to monetary expansion. It uses the same family of data as the euro-area HICP rather than Spain's national CPI, so it is not automatically interchangeable with the general national CPI of INE.

**Limitations:** HICP is not a personal cost-of-living measure and does not track asset purchasing power, such as ownership of housing. Weights change and quality characteristics are adjusted. HICP is not intended to measure total economic well-being; the project does not assume a directional bias. [9, 10]

### 4.6 All-items HICP for the euro area — Eurostat

- **Identifier:** `ipca_ea`
- **Dataset:** `prc_hicp_ainr`
- **Filters:** `freq=A`, `unit=INX_A_AVG`, `coicop18=TOTAL`, `geo=EA`.
- **Frequency and unit:** annual average index; reference 2025=100. [8, 9]
- **Weight:** +1 in `ipca-ea`; zero elsewhere.

**Rationale:** measures price trends across countries sharing the currency and gives context for differing inflation in Spain and the euro area. It is neither substituted for nor added to Spanish HICP.

**Limitations:** the aggregate does not reflect the spending weights of a particular Spanish household; changes in euro-area membership must be considered over long periods.

### 4.7 Nominal final consumption of households and NPISH in Spain — Eurostat

- **Identifier:** `consumo_nominal_es`
- **Dataset:** `nama_10_gdp`
- **Filters:** `freq=A`, `unit=CP_MEUR`, `na_item=P31_S14_S15`, `geo=ES`.
- **Frequency and unit:** annual final consumption expenditure of households and non-profit institutions serving households (NPISH), in millions of current euros. [6, 11]
- **Weight:** +1 in `deflactor-consumo`; zero elsewhere.

**Rationale:** provides an alternative route to approximate implicit private-consumption prices using national accounts, rather than only the HICP adjustment. Its coverage follows national-accounts definitions, not only the monetary expenditure of a CPI basket.

**Limitations:** total nominal expenditure must be adjusted for volume to estimate price change. Its growth alone also reflects greater quantities purchased, changes in composition and population. It does not represent a fixed basket of 2008 quantities in each year.

### 4.8 Real final consumption of households and NPISH in Spain — Eurostat

- **Identifier:** `consumo_real_es`
- **Dataset:** `nama_10_gdp`
- **Filters:** `freq=A`, `unit=CLV_I20`, `na_item=P31_S14_S15`, `geo=ES`.
- **Frequency and unit:** annual chain-linked volume index, 2020=100. [6, 11]
- **Weight:** -1 in `deflactor-consumo`; zero elsewhere.

**Rationale:** removes quantity changes from expenditure growth to construct an implicit private-consumption price index: `(consumo_nominal_es_t / consumo_nominal_es_b) / (consumo_real_es_t / consumo_real_es_b)`.

**Limitations:** price-index information contributes to the construction of real volumes, so this comparison is not wholly independent of the official price statistics. It may be revised, and does not exclusively represent the monetary consumption of an individual household.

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
- Equivalent amount: `A_b × C_t / 100`.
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
| `m3_indice` | <https://data-api.ecb.europa.eu/service/data/BSI/M.U2.Y.V.M30.X.I.U2.2300.Z01.E?startPeriod=2008-01&endPeriod=2026-12&format=csvdata> |
| `pib_real_ea` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?lang=EN&freq=A&unit=CLV_I20&na_item=B1GQ&geo=EA&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `m3_saldo` | <https://data-api.ecb.europa.eu/service/data/BSI/M.U2.Y.V.M30.X.1.U2.2300.Z01.E?startPeriod=2008-01&endPeriod=2026-12&format=csvdata> |
| `pib_nominal_ea` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?lang=EN&freq=A&unit=CP_MEUR&na_item=B1GQ&geo=EA&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `ipca_es` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_ainr?lang=EN&freq=A&unit=INX_A_AVG&coicop18=TOTAL&geo=ES&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `ipca_ea` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_ainr?lang=EN&freq=A&unit=INX_A_AVG&coicop18=TOTAL&geo=EA&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `consumo_nominal_es` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?lang=EN&freq=A&unit=CP_MEUR&na_item=P31_S14_S15&geo=ES&sinceTimePeriod=2008&untilTimePeriod=2026> |
| `consumo_real_es` | <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?lang=EN&freq=A&unit=CLV_I20&na_item=P31_S14_S15&geo=ES&sinceTimePeriod=2008&untilTimePeriod=2026> |

Each source retains its own original reference period and units. Normalising a source means dividing by that same series' value in the selected base year, so ECB and Eurostat indices need not share an original reference year. The resulting ratios are dimensionless.

Results include every requested year. Missing values are not replaced with zeros, extrapolated from the last observation, or bypassed when computing annual changes. Both ECB series independently require 12 valid months in a year to produce the annual mean; month counts appear in the results. A missing required selected-model source or a missing selected-model base-year value causes the run to fail. If a necessary value is missing in a subsequent year, that model's result remains missing. A failed contrast-source download is reported and leaves gaps unless `--estricto` is active. The strict mode also rejects incomplete historical years of the selected model (years before the current calendar year).

The program does not project future years. Even published observations may be revised, estimated or provisional. Observation flags are retained so published data are not represented as final when that status has not been verified. In particular, 2026 was incomplete in the captured source snapshot; availability in a newer run may differ.

### Cache and traceability

A valid response is stored with its exact query URL, UTC capture timestamp and SHA-256 digest. A new online run retrieves the source data again. With `--offline`, the application reads only an existing cache for the same query interval and checks the stored URL and digest. Online failures do not silently fall back to stale responses. The sidecar `*.metadata.json` records sources, dates, digests, application version, model exponents and warnings to allow historical reproduction even after source revisions.

### Historical verification and retained evidence

The original Spanish methodology records a successful 2026-12-28 network capture of the eight series for 2008–2026 after retrying an initially slow request. The retained metadata reports source capture times of approximately 09:25–09:26 UTC. The snapshot contains 18 complete years (2008–2025) and a pending 2026 row, with 10 monthly observations for each of the two M3 series. The result is a project calculation using official statistical inputs, not an official published inflation series.

The historical capture is included under [`examples/reference/`](../examples/reference/), with:

- [Original results CSV](../examples/reference/depreciacion_2008_2026.csv).
- [Original results metadata](../examples/reference/depreciacion_2008_2026.csv.metadata.json), which identifies application version `1.0.0` and retains original cache path strings.
- [Unmodified cache responses and receipts](../examples/reference/cache/) for all eight exact source queries.

The original methodology also records 14 successful unit and integration tests using synthetic observations separate from the captured official data. These are statements about the prior standalone package, not about newly executed tests of this version. Consult [DEVELOPMENT.md](DEVELOPMENT.md) for the current candidate's actual local verification results. No new live data retrieval or reference-URL verification is claimed by this document.

## 7. Results data dictionary

All field identifiers are preserved in Spanish technical form. `*_variacion_pct` and `*_flag` below indicate columns for each source identifier; the corresponding contrast-index fields are explicitly listed.

| Field | Definition |
| --- | --- |
| `anio` | Calendar year of the record. |
| `importe_equivalente_eur` | Estimate selected by `--modelo`, expressed in current EUR. |
| `variacion_anual_pct` | Required amount's change from the previous consecutive year; missing if either value is unavailable. |
| `variacion_acumulada_pct` | Required amount's change compared with the base amount. |
| `perdida_valor_modelo_pct` | Loss of value based on the reciprocal of the factor; negative means appreciation. |
| `indice_modelo_base100` | Selected model's factor × 100. |
| `modelo` | Selected model's exact CLI name. |
| `indices_utilizados` | Source identifiers and their nonzero signed exponents for the selected model. |
| `estado_datos` | Availability and publication/revision status of the selected model (see below). |
| `flags_modelo` | Non-normal observation flags from the selected model's required sources, including relevant base-year observations. |
| `m3_meses_disponibles` / `m3_saldo_meses_disponibles` | Number of valid months per M3 series for the year, 0 to 12. |
| `m3_indice`, `pib_real_ea`, `m3_saldo`, `pib_nominal_ea`, `ipca_es`, `ipca_ea`, `consumo_nominal_es`, `consumo_real_es` | Original annual source values in their source units; for M3, mean of 12 monthly observations. |
| `*_variacion_pct` / `*_flag` | Each source's annual percentage change and observation flags. |
| `importe_monetario_eur` / `monetario_indice_base100` | Adjusted M3 divided by real GDP scenario. |
| `importe_m3_bruto_eur` / `m3_bruto_indice_base100` | Equivalent amount and index adjusted solely by adjusted M3 index growth. |
| `importe_ipca_es_eur` / `ipca_es_indice_base100` | Equivalent amount and index using Spanish HICP. |
| `importe_ipca_ea_eur` / `ipca_ea_indice_base100` | Equivalent amount and index using euro-area HICP. |
| `importe_deflactor_consumo_es_eur` / `deflactor_consumo_es_indice_base100` | Equivalent amount and index using Spain's private-consumption deflator. |
| `importe_deflactor_pib_ea_eur` / `deflactor_pib_ea_indice_base100` | Equivalent amount and index using the euro-area GDP deflator. |
| `diferencia_monetario_vs_ipca_pct` | Monetary amount relative to the Spanish HICP amount, percentage difference, not percentage points. |
| `velocidad_m3_aprox` | Euro-area nominal GDP / average M3 stock, approximate turns per year; diagnostic only. |
| `velocidad_implicita_indice_base100` | 100 × GDP deflator factor / monetary factor, diagnostic identity, not independent validation. |
| `fuentes_con_datos` | Source identifiers with annual observations for the year. |

The selected-model states are `pendiente` (required observations missing), `provisional_o_con_aviso` (current year or flagged observations matching the application's provisional/notice heuristic), `publicado_con_aviso` (other non-normal flags), and `publicado_sujeto_a_revision` (published, still subject to revision). These are application labels, not declarations of the providers' final judgement; source flags must be consulted.

Missing numeric values are represented by empty CSV cells or JSON `null`; absent flag strings remain empty. CSV uses a semicolon separator, technical Spanish headers and UTF-8 with BOM for compatibility. Optionally, `--decimal-coma` uses comma decimal separators. Computations use floating-point precision without intermediate rounding; CSV serialisation uses 10 significant digits. Flags do not constitute evidence of systematic statistical errors and should be examined when relevant to the intended comparison.

## 8. References and technical documentation

The following sources are reproduced from the original methodology dated 2026-12-28. Definitions, technical choices and historical citations can be traced through these URLs. They are retained for evidence; links and publication contents have not been independently rechecked in this migration.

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
