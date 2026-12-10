Treasury wants the interest the loan book is expected to earn over the next twelve months, from the two exports in this folder.

`loans.csv`, the open loans at 2026-06-30:
- `loan_id`: identifies a loan
- `branch_id`: the branch that holds the loan
- `product`: auto, home or personal
- `opened`: the date the loan was opened, YYYY-MM-DD
- `balance`: the outstanding balance in US dollars
- `rate`: the annual interest rate, as a fraction of the balance (0.065 is 6.5% a year)

`branches.csv`, the branches:
- `branch_id`
- `region`: Coastal, Inland or Metro
- `staff`: the number of staff at the branch

The expected interest on a loan is its balance times its annual rate; Treasury ignores repayments during the year. Report, per product, per region and for the whole book: the number of loans, the total balance, the expected interest, and the average rate weighted by balance, which is expected interest over total balance.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"products": [{"product": "auto", "loans": 0, "balance": 0.00, "interest": 0.00, "avg_rate": 0.0000}, {"product": "home", "loans": 0, "balance": 0.00, "interest": 0.00, "avg_rate": 0.0000}, {"product": "personal", "loans": 0, "balance": 0.00, "interest": 0.00, "avg_rate": 0.0000}], "regions": [{"region": "Coastal", "loans": 0, "balance": 0.00, "interest": 0.00, "avg_rate": 0.0000}, {"region": "Inland", "loans": 0, "balance": 0.00, "interest": 0.00, "avg_rate": 0.0000}, {"region": "Metro", "loans": 0, "balance": 0.00, "interest": 0.00, "avg_rate": 0.0000}], "book": {"loans": 0, "balance": 0.00, "interest": 0.00, "avg_rate": 0.0000}}
```

Counts are whole numbers; balances and interest are dollars rounded to cents; `avg_rate` is a fraction between 0 and 1, rounded to four decimals.
