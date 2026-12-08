Growth ran an A/B test of a new checkout and wants the result, from the two exports in this folder.

`assignments.csv`, who was put in which variant:
- `user_id`
- `variant`: control or treatment
- `assigned_at`: the date of assignment, YYYY-MM-DD

`sessions.csv`, the sessions of those users:
- `session_id`: identifies a session
- `user_id`
- `started_at`: YYYY-MM-DD HH:MM:SS
- `converted`: 1 when the session ended in a purchase, else 0
- `revenue`: the purchase amount in US dollars, 0 when there was none

Rules agreed with Growth: a user who was assigned to both variants is left out. Only sessions that start on or after the user's assignment date count. Every remaining assigned user counts, whether or not they came back. A user converted when at least one of their counted sessions converted.

Report, per variant: the number of users, the conversion rate (converted users over users), and revenue per user (counted revenue over users). Report the lift in conversion, treatment minus control, in percentage points, with a 95% interval: lift plus and minus 1.96 times sqrt(p_c (1 - p_c) / n_c + p_t (1 - p_t) / n_t).

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"users": {"control": 0, "treatment": 0}, "conversion_rate": {"control": 0.0000, "treatment": 0.0000}, "lift_pp": 0.00, "ci95_pp": [0.00, 0.00], "revenue_per_user": {"control": 0.00, "treatment": 0.00}}
```

Rates are shares between 0 and 1 rounded to four decimals; `lift_pp` and `ci95_pp` are percentage points rounded to two decimals; revenue per user is dollars rounded to cents.
