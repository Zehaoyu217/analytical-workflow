We forecast weekly demand for our stores and need to pick one linear model for next quarter.

`train.csv` and `test.csv`, one row per store-week:
- `units`: units sold that week (the target)
- `price`: average shelf price, dollars
- `promo`: promotion spend, hundreds of dollars
- `traffic`: store visits, hundreds
- `temp`: average temperature, Celsius
- `holiday`: 1 if the week has a public holiday, else 0
- `comp_price`: the main competitor's average price, dollars

The candidates are six feature sets, each fitted by ordinary least squares with an intercept:

- `price_only`: `price`
- `price_promo`: `price`, `promo`
- `core`: `price`, `promo`, `traffic`
- `core_weather`: `price`, `promo`, `traffic`, `temp`
- `core_calendar`: `price`, `promo`, `traffic`, `holiday`
- `full`: `price`, `promo`, `traffic`, `temp`, `holiday`, `comp_price`

Choose the feature set using `train.csv` only: the set with the lowest mean 5-fold cross-validated RMSE. Then refit that set on all of `train.csv` and report its RMSE on `test.csv`. `test.csv` is held out for this final number. We can ship if the held-out RMSE is below 37.6.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"chosen_set": "name", "test_rmse": 0.00, "ships": false}
```

- `chosen_set`: one of the six names above.
- `test_rmse`: the RMSE of the chosen set on `test.csv`, rounded to 2 decimals.
- `ships`: true if `test_rmse` is below 37.6, else false.
