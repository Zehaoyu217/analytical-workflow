Finance wants the claims position at the end of June by line of business, from the two exports in this folder.

`claims.csv`, the claims register at 2026-06-30:
- `claim_id`: identifies a claim
- `policy_id`: the policy the claim was made on
- `reported`: the date the claim was reported, YYYY-MM-DD
- `status`: open or closed
- `reserve`: the amount set aside for what is still to be paid, in US dollars; 0 once a claim is closed
- `paid`: the amount paid out on the claim so far, in US dollars
- `last_updated`: when the claim's record was last changed, YYYY-MM-DD HH:MM:SS

`policies.csv`, the policies:
- `policy_id`
- `line`: the line of business, home, motor or travel
- `start_date`

Report, per line and for all lines together: the number of claims, the number of open claims, the reserve held on open claims, and the amount paid out so far.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"lines": [{"line": "home", "claims": 0, "open": 0, "open_reserve": 0.00, "paid": 0.00}, {"line": "motor", "claims": 0, "open": 0, "open_reserve": 0.00, "paid": 0.00}, {"line": "travel", "claims": 0, "open": 0, "open_reserve": 0.00, "paid": 0.00}], "all": {"claims": 0, "open": 0, "open_reserve": 0.00, "paid": 0.00}}
```

Counts are whole numbers; reserve and paid are dollars rounded to cents.
