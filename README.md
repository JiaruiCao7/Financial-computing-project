# Can ARIMA beat yesterday’s close?

On 9 April 2025, Cambricon closed at CNY 615.69. The day before, it had closed at 565.96. My ARIMA forecast was 573.97.

Both forecasts missed most of the rise. So why did getting CNY 8.01 closer on that one day matter so much?

Over 78 trading sessions, ARIMA reduced root mean squared error (RMSE) by **CNY 0.153** compared with carrying the previous close forward. When I left 9 April out of the score, that advantage fell to **CNY 0.0015**. I kept the day in the main comparison.

[Nine-page report](reports/cambricon_forecasts.pdf) · [Read on GitHub](reports/cambricon_forecasts.md) · [Walk through the notebook](FC_project.ipynb) · [Check each forecast](results/forecasts.csv) · [Methods and corrections](reports/methods.md)

![Each bar shows the squared error saved by ARIMA relative to the previous close. The largest gain was on 9 April and the largest loss was on 16 January.](figures/gain.svg)

## Which forecast was closer?

The previous close was closer on 46 days and ARIMA on 32. RMSE gives large misses more weight. Mean absolute error (MAE) tells a slightly different story.

| Forecast for the next close | MAE (CNY) | RMSE (CNY) | Correct directions |
| --- | ---: | ---: | ---: |
| Previous close | **21.37** | 31.09 | No call |
| Previous close plus historical drift | 21.41 | 31.08 | 35/78 |
| Previous stock return | 21.42 | 30.95 | 36/78 |
| Previous stock and Shanghai Composite returns | 21.47 | 30.83 | 39/78 |
| Original ARIMA(1,1,2) order, corrected evaluation | 21.45 | **30.82** | 36/78 |
| ARIMA(2,1,0) selected on 2022–2024 | 21.57 | 30.93 | 35/78 |

I chose the order using three [annual validation folds](results/folds.csv) before scoring January to April 2025. The original coursework had already used those dates. This is a retrospective comparison. Choosing the lowest number in the 2025 table would repeat the original selection problem.

The selected model’s MAE was CNY 0.20 higher than the previous close. A [paired block bootstrap](results/paired.csv) gave a 95% interval from −0.42 to +0.77 CNY for that difference. I would need more evidence to claim an improvement.

## Could I at least tell when the forecast was less certain?

I kept the selected ARIMA forecast fixed and changed the width of its 90% prediction interval. A fixed variance covered **36 of 78** closes. Using the latest 20 squared errors covered **72**. GARCH fitted to percentage errors covered **69**.

![The actual closing price and the scaled GARCH interval. Nine sessions fall outside the band.](figures/band.svg)

Coverage alone rewards wide bands. The [interval comparison](results/intervals.csv) also measures width and the size of misses. The 20-session rule had the lowest variance loss (QLIKE), while exponential weighting had the lowest interval score. There is little here to justify preferring GARCH over either simple alternative.

## Reproduce the study

The repository includes 1,160 matching trading dates from 20 July 2020 to 30 April 2025 for Cambricon (688256.SH) and the Shanghai Composite (000001.SH). The two source CSVs are unchanged. No Tushare account or API key is needed.

From the repository root, use Python 3.12 in a fresh environment.

```bash
python -m pip install -r requirements.txt
python -m fcstudy.run
python -m fcstudy.report
python -m pytest -q
```

The report command redraws the two SVGs and typesets the dated [manuscript](reports/cambricon_forecasts.md) with its [saved figures](reports/figures). If you change the study, check the figures and text against the new tables before publishing. The local build uses Matplotlib’s bundled fonts by default.

For an interactive run, install JupyterLab in the same environment and open [FC_project.ipynb](FC_project.ipynb). The notebook reads both CSVs directly. To check the opening example, find 2025-04-09 in [forecasts.csv](results/forecasts.csv) and [influence.csv](results/influence.csv). The latter recomputes each score with one evaluation date left out.

This project grew out of my Financial Computing coursework at BNBU. The [original notebook](https://github.com/JiaruiCao7/Financial-computing-project/blob/b3c16cdc036fe2a179a6de716f7377c714846529/FC_project.ipynb) records the first analysis. The [audit](reports/methods.md) explains why several of those figures changed.
