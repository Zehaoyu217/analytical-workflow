Support wants the customer satisfaction results for the second quarter by queue, from the two exports in this folder.

`responses.csv`, the answers to the survey sent after a support conversation:
- `response_id`: identifies a response
- `ticket_id`: the support ticket the conversation was about
- `agent_id`: the agent who handled the conversation
- `submitted`: the date the customer sent the survey back, YYYY-MM-DD
- `channel`: chat, email or phone
- `score`: the customer's rating of the conversation, from 1 (very dissatisfied) to 5 (very satisfied)

`agents.csv`, the support agents:
- `agent_id`
- `queue`: the queue the agent works in, Billing, Onboarding or Technical
- `start_date`

The quarter covers the surveys sent back from 2026-04-01 to 2026-06-30. Report, for each queue and for Support as a whole: the number of ratings received, the average rating, and CSAT, which is the share of ratings that are 4 or 5. Also report CSAT per channel.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"queues": [{"queue": "Billing", "ratings": 0, "avg_rating": 0.00, "csat": 0.0000}, {"queue": "Onboarding", "ratings": 0, "avg_rating": 0.00, "csat": 0.0000}, {"queue": "Technical", "ratings": 0, "avg_rating": 0.00, "csat": 0.0000}], "overall": {"ratings": 0, "avg_rating": 0.00, "csat": 0.0000}, "csat_by_channel": {"chat": 0.0000, "email": 0.0000, "phone": 0.0000}}
```

Counts are whole numbers; average ratings are rounded to two decimals; CSAT is a share between 0 and 1, rounded to four decimals.
