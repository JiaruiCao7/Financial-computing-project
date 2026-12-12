# Revisiting the Cambricon forecasts

The most useful check was to write down what I knew at the end of 31 December 2024. The close was CNY 658.00. The next session’s close was still unknown. Any code that needed the 2 January close to initialise the first prediction was already a day late.

## What changed in the coursework?

The cell numbers below refer to saved execution counts in the [original notebook](https://github.com/JiaruiCao7/Financial-computing-project/blob/b3c16cdc036fe2a179a6de716f7377c714846529/FC_project.ipynb).

| Original step | What I found | Current treatment |
| --- | --- | --- |
| Data retrieval, 41 | An unused import and a live Tushare call with a placeholder token came before the analysis. The first cell also wrote to the source CSV. | Both snapshots are read locally. All generated tables go into results/. |
| Stationarity, 46–54 | Tests included later observations. A non-rejection under one KPSS specification was taken as a reason to require drift. | Only the development sample enters the diagnostics. I retain drift as a modelling choice for comparability. |
| Grid and residual checks, 61–64 | The candidate residuals were overwritten by the previous loop’s fit. Exceptions and warnings could disappear. | Each fold records convergence, warnings, AIC, BIC and RMSE. Residual checks use the final selected fit. |
| Evaluation, 69–70 | A whole path forecast at a single origin was labelled rolling. | Each forecast uses the latest observed close. A sequential test checks the vectorised filter against explicit one-step predictions. |
| Order selection, 74–75 | Inclusive slices put 31 December in both samples. The same period chose and scored the order. | Chronological validation ends in December 2024. Evaluation begins on 2 January 2025. |
| Direction, 75 and 84 | Changes between neighbouring predictions were compared with changes between observed prices. | Both changes start from the same known close. A flat prediction makes no directional call. |
| ARIMA and GARCH, 84 | A price model received differences as updates. Its forecast was added to the previous price, the first test close was used for warm-up and the estimated variance had no evaluation. | Price observations update the mean model. Each variance forecast uses only past errors. All methods score the same 78 sessions. |

Some exploratory work stays in the historical notebook, including the seasonal decomposition and ACF/PACF plots. The original proposal mentioned LSTM. The comparison here covers the methods actually fitted.

## Data and timing

The stock file is the [Tushare daily snapshot](../cambrian_stock_data_origin.csv) used in the coursework. The [index CSV](../000001.SH.csv) has Chinese headers and thousands separators. The original repository does not identify the index data provider. I use the closes as supplied, with no additional adjustment for corporate actions or dividends. This is a price study.

The [loader](../fcstudy/data.py) sorts the two files separately, checks duplicate dates and OHLC ranges, compares each stock pre-close with the previous close, checks reported price changes within rounding precision and requires identical dates. A missing session in both files could still go undetected. [fit.json](../results/fit.json) gives SHA-256 hashes after converting CRLF line endings to LF.

| Fit through | Validate or evaluate on | Number of forecasts |
| --- | --- | ---: |
| 2021 | 2022 validation | 242 |
| 2022 | 2023 validation | 242 |
| 2023 | 2024 validation | 242 |
| 31 December 2024 | 2 January to 30 April 2025 evaluation | 78 |

I fitted ARIMA(p,1,q) with linear time trend for p and q from 0 to 3. The trend allows drift in the differenced series. Each fold starts with a fresh fit on all earlier data. Within the fold, parameters stay fixed and the state updates after every observation. The winning [pooled RMSE](../results/selection.csv) is the square root of the sum of squared validation errors divided by 726, with the division inside the square root. A model must converge in every fold. Larger price moves have more influence under this loss.

The final fit uses 1,082 prices. The original order goes through the same corrected protocol. The drift benchmark adds the development sample’s average price change. The OLS regressions predict simple stock returns using an intercept and either the last stock return alone or both the last stock and index returns. I multiply one plus the predicted return by the last observed close. A [test](../tests/test_study.py) changes both series from a target date onwards and checks that forecasts through that date stay the same.

## Reading the diagnostics

[ADF and KPSS](../results/stationarity.csv) use an intercept. ADF selects lags by AIC. KPSS uses automatic lags and the bound column marks tabulated limits. For the first differences both tests reject their respective nulls at 5%. That combination does not establish stationarity. Differencing once keeps the original research question intact.

The [Ljung–Box p-value](../results/residuals.csv) for the selected residuals at lag 10 is 0.0032 after accounting for the two autoregressive terms. The ARCH LM test also finds evidence of changing variance. Some dependence remains in the mean errors. Modelling variance alone cannot resolve it.

## Price and interval scores

For target t, the error is observed close minus forecast. MAE averages its absolute value and RMSE takes the square root of its mean square. MAPE divides the absolute error by the observed close before averaging and multiplying by 100. The [monthly table](../results/monthly.csv) keeps all model comparisons on identical dates.

The [influence table](../results/influence.csv) uses previous-close loss minus ARIMA loss. Positive values favour ARIMA. The last column gives the RMSE advantage after dropping that row from both scores. I hold the path fixed because the question is how much each error contributed to the score.

All five variance models share the selected ARIMA mean. I discard the first training residual to avoid the initialisation error. The fixed forecast uses the training mean squared residual. Rolling variance uses the previous 20 squared errors. Exponential weighting starts with the first squared residual and gives each new squared error a weight of 0.06.

For GARCH(1,1), the next variance is the fitted constant plus alpha times the latest squared error plus beta times the latest conditional variance. Both models use a zero-mean Gaussian fit to the ARIMA residuals. The CNY fit gives alpha plus beta of about 1.00000001, at the persistence boundary to numerical precision. I use the final filtered state and avoid dividing by one minus persistence. The scaled fit uses 100 times each error divided by its previous close. Its persistence is 0.8999. To return to CNY squared I multiply its variance by the square of the previous close divided by 100, i.e. (previous close / 100)².

- **QLIKE** averages log(h) + e²/h for forecast variance h and error e. A single squared error is a noisy proxy and can include mean misspecification. Compare losses only on the same scale with the same mean.
- **90% intervals** use the forecast plus or minus 1.645 conditional standard deviations. I count endpoints as covered. These are model-based bands with estimated parameters treated as fixed.
- **Interval score** is the width plus 20 times the distance outside the band, with zero penalty inside. Lower values are better.

In [paired.csv](../results/paired.csv), delta is the first method’s loss minus the reference loss. Negative values favour the first method. I resample the paired daily differences in circular blocks of 3, 5 and 10 sessions, truncate each draw to 78 observations and take the 2.5th and 97.5th percentiles of 5,000 resampled means. The seed is 688256. These are exploratory intervals conditional on the fitted models. Four months give limited information about different market conditions. The procedure neither repeats model selection nor adjusts for multiple comparisons.

## Further reading

- Hyndman and Athanasopoulos, [Time series cross-validation](https://otexts.com/fpp3/tscv.html).
- statsmodels, [ARIMAResults.extend](https://www.statsmodels.org/stable/generated/statsmodels.tsa.arima.model.ARIMAResults.extend.html).
- arch, [Forecasting conditional variance](https://arch.readthedocs.io/en/latest/univariate/forecasting.html).
- Patton (2011), [Volatility forecast comparison using imperfect volatility proxies](https://scholars.duke.edu/publication/792433).
