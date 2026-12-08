The city's transport office wants to know which bike-share stations saw little use in the second quarter, from the two exports in this folder.

`activity.csv`, the daily counts from the stations:
- `station_id`: the station
- `date`: the day, YYYY-MM-DD
- `rentals`: the number of bikes taken out at the station that day
- `returns`: the number of bikes brought back to the station that day

`stations.csv`, the stations:
- `station_id`
- `district`: Canalside, Market, Northgate, Station Quarter or University
- `docks`: the number of docks at the station

The quarter runs from 2026-04-01 to 2026-06-30, 91 days, and every station was in service on every one of them. A station has a quiet day when fewer than 3 bikes are taken out there that day. A station is low-use when at least 46 of its 91 days were quiet. Report, per district and for the city: the number of stations, the number of rentals, the number of quiet station-days (the quiet days of all its stations added up), and the number of low-use stations.

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"districts": [{"district": "Canalside", "stations": 0, "rentals": 0, "quiet_station_days": 0, "low_use_stations": 0}, {"district": "Market", "stations": 0, "rentals": 0, "quiet_station_days": 0, "low_use_stations": 0}, {"district": "Northgate", "stations": 0, "rentals": 0, "quiet_station_days": 0, "low_use_stations": 0}, {"district": "Station Quarter", "stations": 0, "rentals": 0, "quiet_station_days": 0, "low_use_stations": 0}, {"district": "University", "stations": 0, "rentals": 0, "quiet_station_days": 0, "low_use_stations": 0}], "city": {"stations": 0, "rentals": 0, "quiet_station_days": 0, "low_use_stations": 0}}
```

All numbers are whole numbers.
