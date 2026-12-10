Operations wants machine availability for April by production line, from the two exports in this folder.

`stoppages.csv`, the stoppage log kept by the maintenance crews:
- `stoppage_id`: identifies a logged stoppage
- `machine_id`: the machine that was stopped
- `started_at`: when the machine stopped, YYYY-MM-DD HH:MM
- `ended_at`: when it was running again, YYYY-MM-DD HH:MM
- `cause`: mechanical, electrical, material or changeover

`machines.csv`, the machines:
- `machine_id`
- `line`: the production line the machine belongs to, A, B, C or D
- `installed`: the year the machine was installed

Every machine is scheduled to run around the clock for the 30 days of April 2026, 720 hours each. A machine's downtime is the time it stood still in April; its availability is 1 minus its downtime over its scheduled hours. For a line, and for the plant, downtime and scheduled hours are summed over the machines. Report, per line and for the plant: the number of machines, the downtime in hours and the availability. Also name the machine with the most downtime and give its downtime in hours.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"lines": [{"line": "A", "machines": 0, "downtime_hours": 0.00, "availability": 0.0000}, {"line": "B", "machines": 0, "downtime_hours": 0.00, "availability": 0.0000}, {"line": "C", "machines": 0, "downtime_hours": 0.00, "availability": 0.0000}, {"line": "D", "machines": 0, "downtime_hours": 0.00, "availability": 0.0000}], "plant": {"machines": 0, "downtime_hours": 0.00, "availability": 0.0000}, "worst_machine": {"machine_id": "M00", "downtime_hours": 0.00}}
```

Counts are whole numbers; hours are rounded to two decimals; availability is a share between 0 and 1, rounded to four decimals.
