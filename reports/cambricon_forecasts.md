<!-- FINANCIAL COMPUTING    ·    688256.SH / JiaruiCao7/Financial-computing-project / b6b8950f959dee0a063d51bf23559d54f99df913 -->

<!-- FORECAST AUDIT    /    JAN–APR 2025 -->

# Can ARIMA beat yesterday’s close?

*Jiarui Cao · 18 December 2026 · [Analysis version b6b8950](https://github.com/JiaruiCao7/Financial-computing-project/tree/b6b8950f959dee0a063d51bf23559d54f99df913)*

> On 9 April, I was over CNY 41 out. That one forecast accounts for almost the entire reduction in squared error over four months.

Cambricon closed at CNY 565.96 on 8 April 2025. My one-step ARIMA forecast was 573.97. The actual close was 615.69. Carrying the last price forward missed by 49.73, so ARIMA came 8.01 closer. Why did that difference matter so much?

| One session ahead | Closer days | MAE | RMSE |
| --- | ---: | ---: | ---: |
| Previous close | 46 of 78 | 21.37 | 31.09 |
| **Selected ARIMA(2,1,0)** | 32 of 78 | 21.57 | 30.93 |

*Errors are in CNY per share. The number of closer days compares these two forecasts only. I use unrounded values to calculate differences.*

### Which error would I want to reduce?

If I care about the average number of yuan I missed by, I’d keep the previous close. Its mean absolute error (MAE) was CNY 0.20 lower. If large misses matter disproportionately, the root mean squared error (RMSE) favours ARIMA by CNY 0.153.

I took each day out of the score in turn, keeping the forecasts themselves fixed. Without 9 April the RMSE advantage shrank to CNY 0.0015. I kept the date. It belongs in the period I set out to describe.

### Could I tell when the forecast was less certain?

I kept the price forecast and changed the way I drew a 90% prediction interval around it. A constant width covered 36 of the 78 closes. Using the last 20 squared errors covered 72. That second interval was also more than three times as wide on average, so I checked what I was paying in width to cover the extra days.

### How much confidence would I put in the result?

I’d need more dates before claiming a dependable advantage. I rebuilt the timing and model selection after the original coursework had already used these months. The comparison is retrospective. It tells me how these forecasts scored on the supplied closes. I haven’t evaluated a trading strategy.

[Daily forecasts](../results/forecasts.csv) · [Point errors](../results/point.csv) · [Date influence](../results/influence.csv) · [Interval scores](../results/intervals.csv)

---

<!-- INPUTS    /    THE FIRST FORECAST -->

## What could I know on 31 December?

> The first forecast is an easy place to look for a mistake. If I need the close on 2 January to initialise it, I’m already a day late.

I matched daily Cambricon closes (688256.SH) to the Shanghai Composite (000001.SH). Both files contain 1,160 dates from 20 July 2020 to 30 April 2025. I sorted each series by trading date before checking that their calendars agreed.

| Forecast origin | Target session | Known close | ARIMA | Actual close |
| --- | ---: | ---: | ---: | ---: |
| 31 Dec 2024 | 2 Jan 2025 | 658.00 | 653.57 | 645.62 |
| 2 Jan 2025 | 3 Jan 2025 | 645.62 | 647.90 | 621.00 |
| 3 Jan 2025 | 6 Jan 2025 | 621.00 | 621.16 | 649.48 |

### How the price enters the next row

The first miss was 645.62 − 653.57 = −7.95. When the next forecast became due, I had the observed 645.62 and could update the model state. A path generated all at once on 31 December wouldn’t get to use that observation.

I estimate the coefficients once at the start of each evaluation period. The state-space filter then moves forward one observed price at a time. The test suite compares the first eight vectorised predictions with explicit one-step forecasts and updates, for both ARIMA orders.

### What I checked in the two files

The loader checks for duplicate dates, missing or invalid prices and inconsistent open, high, low and close values. It checks the stock code, the reported previous close and each percentage change. The index file needs Chinese column names and thousands separators handled on input.

Shared dates still leave one possibility open. If both files omit the same session, matching the calendars won’t find it. The source checksums in the fit log let me tell whether I’m using the same two files again after normalising line endings.

### What the prices represent

The stock snapshot came from Tushare. I couldn’t identify the index provider from the original files. I used the supplied closes without further dividend or corporate-action adjustments. A one-session price error has a different interpretation from a return earned by holding the stock.

[Stock snapshot](../cambrian_stock_data_origin.csv) · [Index snapshot](../000001.SH.csv) · [Loader](../fcstudy/data.py) · [Fit and hashes](../results/fit.json) · [Timing tests](../tests/test_study.py)

---

<!-- MODEL CHOICE    /    THREE EARLIER YEARS -->

## Which order would I have picked?

> The original ARIMA order has the smallest RMSE in the 2025 table. I wanted to know which order I’d have chosen if the selection code had stopped at December 2024.

I tried every combination of zero to three autoregressive terms and zero to three moving-average terms. I differenced once throughout. A linear trend in the price model allows drift in the changes. Each candidate needed to converge in all three annual folds.

| Training ends | First target | Validation year | Sessions |
| --- | ---: | ---: | ---: |
| 31 Dec 2021 | 4 Jan 2022 | 2022 | 242 |
| 30 Dec 2022 | 3 Jan 2023 | 2023 | 242 |
| 29 Dec 2023 | 2 Jan 2024 | 2024 | 242 |

### One score for 726 predictions

I refitted on the growing history at each year boundary. Within a year I only updated the state. For each order I added the squared errors over all 726 forecasts, divided by 726 and took the square root. This puts more weight on large misses in yuan. Averaging three annual RMSEs would give a different score.

| Order | 2022 RMSE | 2023 RMSE | 2024 RMSE | Pooled RMSE |
| --- | ---: | ---: | ---: | ---: |
| **(2,1,0)** | 2.356 | 9.083 | 14.453 | 9.9488 |
| (0,1,1) | 2.352 | 9.164 | 14.470 | 9.9816 |
| (0,1,0) | 2.366 | 9.190 | 14.496 | 10.0034 |
| (1,1,2) from coursework | 2.383 | 9.160 | 14.777 | 10.1317 |

*Four of 16 candidates, in CNY. The full fold table also records convergence, information criteria and warnings for all 48 fits.*

### Why I kept the old order in the comparison

The first two rows differ by about CNY 0.033 on this loss. I locked in (2,1,0) and fitted it to all 1,082 development prices. I put the original (1,1,2) through the same one-step evaluation so I could distinguish the choice of order from the change in timing.

Selecting again after looking at the next 78 outcomes would give those prices a second job. I’d then be using them to choose the forecast I was scoring.

[Fold log](../results/folds.csv) · [All 16 orders](../results/selection.csv) · [Selection code](../fcstudy/mean.py) · [Coursework audit](../reports/methods.md)

---

<!-- POINT FORECASTS    /    SIX METHODS -->

## Does the index help?

> Adding yesterday’s Shanghai Composite return got three more directions right. The mean price error went up by about four fen.

The two return regressions use the same history. I fit a line with an intercept and the previous stock return. In the second fit I add the previous index return. For either model, I multiply the last close by one plus the predicted simple return to get back to CNY.

| Method | MAE | RMSE | MAPE | Direction |
| --- | ---: | ---: | ---: | ---: |
| **Previous close** | 21.37 | 31.09 | 3.19% | No call |
| Previous close plus drift | 21.41 | 31.08 | 3.20% | 35 / 78 |
| Lagged stock return | 21.42 | 30.95 | 3.21% | 36 / 78 |
| Stock and index returns | 21.47 | 30.83 | 3.22% | 39 / 78 |
| Original order (1,1,2) | 21.45 | 30.82 | 3.21% | 36 / 78 |
| Selected order (2,1,0) | 21.57 | 30.93 | 3.23% | 35 / 78 |

*All six rows use the same 78 sessions. MAE and RMSE are in CNY. MAPE averages absolute errors divided by actual closes. Drift adds the development sample’s mean daily change.*

### Direction needs a starting price

The previous close on 3 January was 645.62. ARIMA predicted 647.90, an increase. The close fell to 621.00. Comparing 647.90 with the previous forecast of 653.57 would count that as a fall and award a correct call for the wrong reason.

```text
forecast direction = sign(forecast for today - last observed close)
actual direction   = sign(close today        - last observed close)
```

A forecast exactly equal to the previous close makes no directional call. I leave its hit rate blank. The definition also explains why a model can get a direction right and still miss most of a price move.

### What I’d say about the extra variable

The five-session paired bootstrap interval for the change in MAE with the index runs from −0.31 to +0.41 CNY. That leaves room for a small gain or a small loss. A better hit count alone tells me little about the size of the errors.

[Return regressions](../fcstudy/mean.py) · [Direction and losses](../fcstudy/evaluate.py) · [Scores](../results/point.csv) · [Paired intervals](../results/paired.csv)

---

<!-- INFLUENCE    /    9 APRIL -->

## What did CNY 8.01 buy in squared error?

> The previous close missed by 49.73 on 9 April. ARIMA missed by 41.72. The difference gets multiplied by the sum of those two errors when I square them.

```text
9 April     49.7300² - 41.7214²    =    +732.40 CNY²
16 January 101.9600² - 105.0926²   =    -648.62 CNY²
All 78 days together                     +739.44 CNY²
```

*I subtract the selected model’s squared error from the previous close’s. Positive values favour ARIMA. Figures use full precision before rounding.*

![Squared error saved each session, with 9 April the largest gain and 16 January the largest loss.](figures/error_by_day.png)

*One bar per trading session, in CNY². The largest positive bar accounts for 99% of the net gain. Other large positive and negative contributions nearly cancel.*

### What made the forecast move up?

The stock went from 638.00 to 565.16 and then 565.96. That gave the model two price changes, −72.84 and +0.80. Using the fitted drift of 0.409 and lag coefficients of 0.06294 and −0.10341 gives the following approximation.

```text
next change = 0.409 + 0.06294(0.80 - 0.409) - 0.10341(-72.84 - 0.409)
            = about 8.01 CNY
```

The older fall enters with a negative coefficient. That’s most of the increase in the forecast. I can trace the number back to the fitted model. I can’t infer why the share price rose on 9 April from those two lags.

[Prices and forecasts](../results/forecasts.csv) · [Daily gains](../results/influence.csv) · [Model coefficients](../results/fit.json)

---

<!-- SENSITIVITY    /    DAYS AND MONTHS -->

## How much does one date change the answer?

> I left each day out of the score once. The RMSE advantage stayed positive all 78 times, but the smallest one was less than a fifth of a fen.

| Session left out | Squared gain on that day | RMSE advantage on the rest |
| --- | ---: | ---: |
| None | All dates included | 0.1529 |
| 7 January | +630.17 | 0.0234 |
| 16 January | −648.62 | 0.3120 |
| 24 February | +601.88 | 0.0288 |
| **9 April** | +732.40 | 0.0015 |

*Squared gains are in CNY² and the RMSE differences in CNY. I keep the sequence of forecasts fixed. Removing a price from the history and refitting would change later predictions as well.*

### Which months tell the same story?

| Month | Days | MAE, last close | MAE, ARIMA | RMSE, last close | RMSE, ARIMA |
| --- | ---: | ---: | ---: | ---: | ---: |
| January | 18 | 24.08 | 23.05 | 34.25 | 33.98 |
| February | 18 | 26.50 | 26.91 | 39.40 | 39.10 |
| March | 21 | 19.46 | 20.11 | 26.03 | 26.22 |
| April | 21 | 16.55 | 17.16 | 23.98 | 23.79 |

January favoured ARIMA on both scores. March favoured the previous close on both. In February and April they split. Across the four months ARIMA added CNY 15.39 in total absolute error, even as it saved 739.44 in total squared error.

### Keeping nearby days together

For the MAE comparison I took each day’s absolute ARIMA error minus the absolute previous-close error. I sampled starting dates with replacement and copied consecutive blocks, wrapping at the end. I trimmed each resample to 78 days and kept its mean. The table below gives the middle 95% of 5,000 such means for each block length.

| Sessions per block | MAE difference | Lower | Upper |
| --- | ---: | ---: | ---: |
| 3 | +0.197 | −0.445 | +0.830 |
| 5 | +0.197 | −0.423 | +0.773 |
| 10 | +0.197 | −0.401 | +0.779 |

*Here positive means a larger ARIMA loss. Seed 688256. These exploratory intervals hold the fitted forecasts fixed, omit model selection uncertainty and make no multiplicity adjustment.*

[All omissions](../results/influence.csv) · [Monthly scores](../results/monthly.csv) · [Bootstrap results](../results/paired.csv) · [Resampling code](../fcstudy/evaluate.py)

---

<!-- UNCERTAINTY    /    FIVE WIDTHS -->

## How wide should tomorrow’s band be?

> A constant band around the ARIMA forecast was about CNY 29 wide. It missed 42 of the 78 closes. I kept the centre and tried four ways to let the width change.

I drop the first development residual to avoid the initialisation error. At each forecast origin I can use the residuals already observed. I draw the band from the point forecast minus 1.645 times the predicted standard deviation to the forecast plus the same amount.

| Variance estimate | Covered | Width | QLIKE | Interval score |
| --- | ---: | ---: | ---: | ---: |
| Constant | 36 / 78 | 28.84 | 16.788 | 246.85 |
| **Last 20 errors** | 72 / 78 | 101.38 | 7.969 | 152.52 |
| Exponential weighting | 71 / 78 | 100.30 | 8.036 | 152.41 |
| GARCH in yuan | 71 / 78 | 100.05 | 8.183 | 156.74 |
| Scaled GARCH | 69 / 78 | 99.82 | 8.127 | 157.02 |

*Widths and interval scores are in CNY. Lower losses are better. Endpoints count as covered. The nominal coverage is 90%.*

![The scaled GARCH band surrounds the selected forecast. Nine closing prices lie outside it.](figures/daily_band.png)

*The line follows the observed close. The shaded area is the scaled GARCH prediction interval. Nine points in orange fall outside it.*

### Why the two simple rules were competitive

The rolling rule gives equal weight to the previous 20 squared errors. Exponential weighting gives 6% to the most recent squared error and retains 94% of the earlier estimate. Both respond to large misses without fitting another model.

The rolling rule had the smallest variance loss. Exponential weighting had the smallest interval score, by only CNY 0.11 over the rolling rule. I’d look at how each score treats a near miss before making much of that difference.

[Forecast bands](../results/forecasts.csv) · [Variance code](../fcstudy/variance.py) · [Interval results](../results/intervals.csv)

---

<!-- INTERPRETATION    /    THE COST OF A MISS -->

## What if the band misses by less than a yuan?

> The 20-session upper limit on 9 April was 614.76. The close was 615.69. Counting that as one miss gives it the same weight as a close far outside the band.

For a 90% interval I charge the width plus 20 times the distance beyond the nearer endpoint if the close falls outside. The multiplier is 2 divided by the 10% left outside a nominal 90% band. A close inside pays just the width.

| 9 April | Lower | Upper | Width | Score |
| --- | ---: | ---: | ---: | ---: |
| Constant | 559.55 | 588.39 | 28.84 | 574.83 |
| Last 20 errors | 533.18 | 614.76 | 81.58 | 100.21 |
| Exponential weighting | 523.97 | 623.96 | 99.99 | 99.99 |
| **Scaled GARCH** | 528.82 | 619.12 | 90.30 | 90.30 |

*One date, one common forecast of CNY 573.97. The 20-session band missed by about 0.93, adding about 18.63 to its width. All scores use unrounded endpoints.*

### What changes when I express errors as percentages?

In GARCH(1,1), tomorrow’s variance depends on a constant, today’s squared error and today’s variance. In CNY the last two coefficients summed to about 1.00000001. At that boundary I used the final filtered variance to continue the recursion. Dividing the constant by one minus persistence would be unstable.

A ten-yuan error has a different scale at a price of 100 and a price of 700. I fitted the second model to 100 times the error divided by the previous close. Persistence fell to 0.8999. Multiplying the predicted variance by (previous close / 100)² returns it to CNY².

### What does QLIKE tell me?

I average log(h) + error² / h, using forecast variance h. Scaled GARCH’s loss exceeded the rolling rule’s by 0.158. The five-session bootstrap interval for that gap was −0.055 to +0.499. The observed squared error is a noisy guide to variance and can also reflect a poor forecast of the mean.

A better score on 9 April doesn’t settle the choice over four months. On both average losses I’d keep the simple rules in the comparison.

[Conditional variances](../fcstudy/variance.py) · [Persistence](../results/fit.json) · [Loss differences](../results/paired.csv)

---

<!-- REPRODUCTION    /    COURSEWORK AUDIT -->

## What would I check on a fresh run?

> I’d look at the first forecast and the dates used to choose the order before looking at the last decimal place of the score.

In the coursework I had overlapping date slices and a path from one starting point labelled as a rolling forecast. An earlier fit could also supply the wrong residuals. I corrected the time boundary, carried prices into the filter and linked the residual checks to the selected fit. The original notebook is still available through the audit below.

### What the residuals leave open

On the development price changes the augmented Dickey–Fuller test rejects a unit root. The KPSS test also rejects level stationarity at 5%. The tests start from different null hypotheses. I kept one difference for comparability and treated stationarity as an open modelling question.

For the selected fit, the Ljung–Box p-value at lag 10 is 0.0032 after allowing for two autoregressive terms. The ARCH test also finds strong evidence of changing variance. Widening a band when errors grow won’t resolve serial dependence in the mean errors.

### Run from the repository root

Use a fresh Python 3.12 environment. Both input files are included. I’d run the tests before replacing any result tables, so the reproduction test still has the published values to compare against.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m fcstudy.run
python -m fcstudy.report
```

The test suite changes both price series from a target date onwards and checks that the forecasts through that date stay the same. It also rebuilds the point, interval and paired comparisons in a temporary directory. The report command typesets this dated interpretation. A new sample would need a fresh reading of the results.

### What would change my view?

I’d freeze the order, the previous-close benchmark and the error measure before seeing a later period. I’d record each forecast as it becomes available. If an advantage survived several different months and no single date carried so much of it, I’d have a stronger reason to prefer that model.

[Corrections and sources](../reports/methods.md) · [Stationarity](../results/stationarity.csv) · [Residuals](../results/residuals.csv) · [Tests](../tests/test_study.py) · [Notebook](../FC_project.ipynb)
