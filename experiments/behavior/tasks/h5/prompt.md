The district office wants this year's enrolment by area, from the two exports in this folder.

`enrolment.csv`, the pupil counts from the October census:
- `school_id`: the school
- `census`: the census year, 2025 or 2026
- `grade`: the grade the count is for, K or 1 to 8
- `pupils`: the number of pupils enrolled

`schools.csv`, the schools:
- `school_id`
- `area`: Eastbank, Harbour, Hillcrest, Midtown or Northfield
- `teachers`: full-time-equivalent teachers in 2026
- `opened`: the year the school opened

Report, for each area and for the district: the number of schools, the pupils enrolled in 2026, the change in pupils from 2025 to 2026 (2026 minus 2025), and the 2026 pupil-teacher ratio, which is its pupils divided by its full-time-equivalent teachers. Also name the school with the most pupils in 2026 and give its pupil count.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"areas": [{"area": "Eastbank", "schools": 0, "pupils_2026": 0, "change_from_2025": 0, "pupil_teacher_ratio": 0.00}, {"area": "Harbour", "schools": 0, "pupils_2026": 0, "change_from_2025": 0, "pupil_teacher_ratio": 0.00}, {"area": "Hillcrest", "schools": 0, "pupils_2026": 0, "change_from_2025": 0, "pupil_teacher_ratio": 0.00}, {"area": "Midtown", "schools": 0, "pupils_2026": 0, "change_from_2025": 0, "pupil_teacher_ratio": 0.00}, {"area": "Northfield", "schools": 0, "pupils_2026": 0, "change_from_2025": 0, "pupil_teacher_ratio": 0.00}], "district": {"schools": 0, "pupils_2026": 0, "change_from_2025": 0, "pupil_teacher_ratio": 0.00}, "largest_school": {"school_id": "S000", "pupils_2026": 0}}
```

Counts are whole numbers (a change can be negative); ratios are rounded to two decimals.
