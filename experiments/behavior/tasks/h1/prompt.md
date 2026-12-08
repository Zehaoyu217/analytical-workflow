Product wants weekly active users for March, from the two exports in this folder.

`events.csv`, the event log:
- `event_id`: identifies an event
- `user_id`: the user
- `ts`: when it happened, UTC, YYYY-MM-DD HH:MM:SS
- `kind`: open, edit, export or heartbeat

`users.csv`, the account list:
- `user_id`
- `plan`: free or pro
- `signup_date`

A user is active in a week when they have at least one event in it other than a `heartbeat` (heartbeats come from a background sync, not from the user). Weeks run Monday to Sunday. Report the four weeks that start on 2026-03-02, 2026-03-09, 2026-03-16 and 2026-03-23: for each, the number of active users, and how many of them are on the pro plan, on the free plan, or have no plan on record ("unknown"). Also report retention from the first week to the second: the share of the first week's active users who are active again in the second.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"weekly": [{"week_start": "2026-03-02", "active": 0, "pro": 0, "free": 0, "unknown": 0}, {"week_start": "2026-03-09", "active": 0, "pro": 0, "free": 0, "unknown": 0}, {"week_start": "2026-03-16", "active": 0, "pro": 0, "free": 0, "unknown": 0}, {"week_start": "2026-03-23", "active": 0, "pro": 0, "free": 0, "unknown": 0}], "retention_w1_w2": 0.0000}
```

Counts are whole users; `retention_w1_w2` is a share between 0 and 1, rounded to four decimals.
