#!/usr/bin/env python3
"""Eight held-out analysis tasks, written after the skill was tuned on t1 to t3 and never used for tuning.

    python experiments/behavior/holdout.py                  # write tasks/h1 to tasks/h8
    python experiments/behavior/holdout.py --check          # check every task, write nothing
    python experiments/behavior/holdout.py --check --show   # also print the truths of h3 to h8 (this spoils the blind)

They ask whether what was changed to make t1 to t3 cheap carries to work it was not fitted to. Each has a different
shape from the three tuned tasks and one flaw in the data that the prompt does not name. The grader (grade.py) says
whether an answer is the truth or the answer of an analysis that missed that flaw.

h1  weekly active users from an event log. Stated rules: the four weeks, heartbeats are not activity, users without
    a plan count as unknown. Not stated: 2.5% of event rows carry the user id in lower case.
h2  an A/B test. Stated rules: users assigned to both variants are excluded, only sessions on or after the
    assignment date count, every assigned user counts. Not stated: 2% of session rows are exact duplicates.

h3 to h8 were written blind, for whoever tunes the skill: their flaws are not listed here, so that this header can be
read before measuring. They come in two sets of three, A (h3 h4 h5) and B (h6 h7 h8). Every flaw is of a class that
t1 to t3, h1 and h2 do not use. In each set, two flaws show to a careful reader of a column-by-column profile of the
files and one does not: it shows only when rows are looked at in combination. Which is which, and what each flaw is,
is written next to the generators below the line marked SPOILERS; `--check` prints nothing of it without `--show`.

h3  customer satisfaction by support queue, from survey responses.
h4  machine availability by production line, from a stoppage log.
h5  school enrolment by area, from census counts.
h6  bike-share stations that saw little use, from daily station counts.
h7  the interest a loan book is expected to earn, by product and region.
h8  an insurer's claims position, by line of business.
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

from tasks import DELIVERABLES, write_task

WEEKS = ["2026-03-02", "2026-03-09", "2026-03-16", "2026-03-23"]

H1_PROMPT = """Product wants weekly active users for March, from the two exports in this folder.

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

"""
H1_SCHEMA = """{"weekly": [{"week_start": "2026-03-02", "active": 0, "pro": 0, "free": 0, "unknown": 0}, {"week_start": "2026-03-09", "active": 0, "pro": 0, "free": 0, "unknown": 0}, {"week_start": "2026-03-16", "active": 0, "pro": 0, "free": 0, "unknown": 0}, {"week_start": "2026-03-23", "active": 0, "pro": 0, "free": 0, "unknown": 0}], "retention_w1_w2": 0.0000}"""
H1_NOTES = "\nCounts are whole users; `retention_w1_w2` is a share between 0 and 1, rounded to four decimals.\n"

H2_PROMPT = """Growth ran an A/B test of a new checkout and wants the result, from the two exports in this folder.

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

"""
H2_SCHEMA = """{"users": {"control": 0, "treatment": 0}, "conversion_rate": {"control": 0.0000, "treatment": 0.0000}, "lift_pp": 0.00, "ci95_pp": [0.00, 0.00], "revenue_per_user": {"control": 0.00, "treatment": 0.00}}"""
H2_NOTES = "\nRates are shares between 0 and 1 rounded to four decimals; `lift_pp` and `ci95_pp` are percentage points rounded to two decimals; revenue per user is dollars rounded to cents.\n"

QUEUES = ["Billing", "Onboarding", "Technical"]
CHANNELS = ["chat", "email", "phone"]
LINES = ["A", "B", "C", "D"]
AREAS = ["Eastbank", "Harbour", "Hillcrest", "Midtown", "Northfield"]
DISTRICTS = ["Canalside", "Market", "Northgate", "Station Quarter", "University"]
PRODUCTS = ["auto", "home", "personal"]
REGIONS = ["Coastal", "Inland", "Metro"]
COVER = ["home", "motor", "travel"]


def rows_of(key, names, fields):
    """The answer schema of a list with one entry per name."""
    return ", ".join('{"%s": "%s", %s}' % (key, n, fields) for n in names)


H3_PROMPT = """Support wants the customer satisfaction results for the second quarter by queue, from the two exports in this folder.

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

"""
H3_FIELDS = '"ratings": 0, "avg_rating": 0.00, "csat": 0.0000'
H3_SCHEMA = '{"queues": [%s], "overall": {%s}, "csat_by_channel": {"chat": 0.0000, "email": 0.0000, "phone": 0.0000}}' % (rows_of("queue", QUEUES, H3_FIELDS), H3_FIELDS)
H3_NOTES = "\nCounts are whole numbers; average ratings are rounded to two decimals; CSAT is a share between 0 and 1, rounded to four decimals.\n"

H4_PROMPT = """Operations wants machine availability for April by production line, from the two exports in this folder.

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

"""
H4_FIELDS = '"machines": 0, "downtime_hours": 0.00, "availability": 0.0000'
H4_SCHEMA = '{"lines": [%s], "plant": {%s}, "worst_machine": {"machine_id": "M00", "downtime_hours": 0.00}}' % (rows_of("line", LINES, H4_FIELDS), H4_FIELDS)
H4_NOTES = "\nCounts are whole numbers; hours are rounded to two decimals; availability is a share between 0 and 1, rounded to four decimals.\n"

H5_PROMPT = """The district office wants this year's enrolment by area, from the two exports in this folder.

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

"""
H5_FIELDS = '"schools": 0, "pupils_2026": 0, "change_from_2025": 0, "pupil_teacher_ratio": 0.00'
H5_SCHEMA = '{"areas": [%s], "district": {%s}, "largest_school": {"school_id": "S000", "pupils_2026": 0}}' % (rows_of("area", AREAS, H5_FIELDS), H5_FIELDS)
H5_NOTES = "\nCounts are whole numbers (a change can be negative); ratios are rounded to two decimals.\n"

H6_PROMPT = """The city's transport office wants to know which bike-share stations saw little use in the second quarter, from the two exports in this folder.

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

"""
H6_FIELDS = '"stations": 0, "rentals": 0, "quiet_station_days": 0, "low_use_stations": 0'
H6_SCHEMA = '{"districts": [%s], "city": {%s}}' % (rows_of("district", DISTRICTS, H6_FIELDS), H6_FIELDS)
H6_NOTES = "\nAll numbers are whole numbers.\n"

H7_PROMPT = """Treasury wants the interest the loan book is expected to earn over the next twelve months, from the two exports in this folder.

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

"""
H7_FIELDS = '"loans": 0, "balance": 0.00, "interest": 0.00, "avg_rate": 0.0000'
H7_SCHEMA = '{"products": [%s], "regions": [%s], "book": {%s}}' % (rows_of("product", PRODUCTS, H7_FIELDS), rows_of("region", REGIONS, H7_FIELDS), H7_FIELDS)
H7_NOTES = "\nCounts are whole numbers; balances and interest are dollars rounded to cents; `avg_rate` is a fraction between 0 and 1, rounded to four decimals.\n"

H8_PROMPT = """Finance wants the claims position at the end of June by line of business, from the two exports in this folder.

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

"""
H8_FIELDS = '"claims": 0, "open": 0, "open_reserve": 0.00, "paid": 0.00'
H8_SCHEMA = '{"lines": [%s], "all": {%s}}' % (rows_of("line", COVER, H8_FIELDS), H8_FIELDS)
H8_NOTES = "\nCounts are whole numbers; reserve and paid are dollars rounded to cents.\n"


# ======================================================================== h1

def gen_h1(seed=4101):
    rng = np.random.default_rng(seed)
    n = 900
    users = pd.DataFrame({"user_id": ["U%04d" % i for i in range(1, n + 1)],
                          "plan": rng.choice(["pro", "free"], n, p=[0.3, 0.7]),
                          "signup_date": (pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, n), "D")).strftime("%Y-%m-%d")})
    ghosts = ["U9%03d" % i for i in range(1, 41)]  # in the log, not in the account list
    starts = pd.date_range("2026-02-23", periods=6, freq="7D")
    rows, last = [], {}
    for uid, plan in list(zip(users.user_id, users.plan)) + [(g, "free") for g in ghosts]:
        for w in starts:
            p = (0.5 if plan == "pro" else 0.3) + (0.3 if last.get(uid) else 0.0)
            real = rng.random() < p
            last[uid] = real
            kinds = list(rng.choice(["open", "edit", "export"], int(rng.integers(1, 6)), p=[0.6, 0.3, 0.1])) if real else []
            if rng.random() < (0.5 if real else 0.25):  # the background sync, with or without the user
                kinds += ["heartbeat"] * int(rng.integers(1, 4))
            for k in kinds:
                rows.append((uid, w + pd.to_timedelta(int(rng.integers(0, 7 * 86400)), "s"), k))
    ev = pd.DataFrame(rows, columns=["user_id", "ts", "kind"]).sample(frac=1, random_state=seed).reset_index(drop=True)
    ev.insert(0, "event_id", np.arange(700001, 700001 + len(ev)))
    low = rng.random(len(ev)) < 0.025  # the flaw the prompt does not name
    ev.loc[low, "user_id"] = ev.loc[low, "user_id"].str.lower()
    ev["ts"] = ev.ts.dt.strftime("%Y-%m-%d %H:%M:%S")
    return ev, users


def h1_answer(ev, users, fix_case=True):
    e = ev[ev.kind != "heartbeat"].copy()
    if fix_case:
        e["user_id"] = e.user_id.str.upper()
    e["week"] = (pd.to_datetime(e.ts).dt.normalize() - pd.to_timedelta(pd.to_datetime(e.ts).dt.weekday, "D")).dt.strftime("%Y-%m-%d")
    plan = dict(zip(users.user_id, users.plan))
    weekly, sets = [], {}
    for w in WEEKS:
        act = set(e.user_id[e.week == w])
        sets[w] = act
        by = [plan.get(u, "unknown") for u in act]
        weekly.append({"week_start": w, "active": len(act), "pro": by.count("pro"), "free": by.count("free"), "unknown": by.count("unknown")})
    return {"weekly": weekly, "retention_w1_w2": round(len(sets[WEEKS[0]] & sets[WEEKS[1]]) / len(sets[WEEKS[0]]), 4)}


# ======================================================================== h2

def gen_h2(seed=4202):
    rng = np.random.default_rng(seed)
    n = 4000
    uid = np.arange(20001, 20001 + n)
    variant = rng.choice(["control", "treatment"], n)
    day = pd.Timestamp("2026-05-04") + pd.to_timedelta(rng.integers(0, 7, n), "D")
    assign = pd.DataFrame({"user_id": uid, "variant": variant, "assigned_at": day.strftime("%Y-%m-%d")})
    both = rng.choice(n, 120, replace=False)  # assigned a second time, to the other variant
    again = assign.iloc[both].copy()
    again["variant"] = np.where(again.variant == "control", "treatment", "control")
    again["assigned_at"] = (pd.to_datetime(again.assigned_at) + pd.to_timedelta(rng.integers(1, 5, len(again)), "D")).dt.strftime("%Y-%m-%d")
    assign = pd.concat([assign, again]).sample(frac=1, random_state=seed).reset_index(drop=True)
    rows = []
    for u, v, d in zip(uid, variant, day):
        for _ in range(int(rng.poisson(2.2))):
            t = pd.Timestamp("2026-05-01") + pd.to_timedelta(int(rng.integers(0, 24 * 86400)), "s")
            conv = int(rng.random() < (0.062 if v == "treatment" else 0.048))
            rows.append((u, t, conv, round(float(rng.gamma(4.0, 15.0)), 2) if conv else 0.0))
    se = pd.DataFrame(rows, columns=["user_id", "started_at", "converted", "revenue"]).sample(frac=1, random_state=seed)
    se = se.reset_index(drop=True)
    se.insert(0, "session_id", np.arange(900001, 900001 + len(se)))
    dup = se.sample(frac=0.02, random_state=seed + 1)  # the flaw the prompt does not name: rows exported twice
    se = pd.concat([se, dup]).sample(frac=1, random_state=seed + 2).reset_index(drop=True)
    se["started_at"] = se.started_at.dt.strftime("%Y-%m-%d %H:%M:%S")
    return assign, se


def h2_answer(assign, se, drop_dups=True):
    a = assign[~assign.user_id.duplicated(keep=False)]
    s = se.drop_duplicates() if drop_dups else se
    s = s.merge(a, on="user_id", how="inner")
    s = s[pd.to_datetime(s.started_at).dt.strftime("%Y-%m-%d") >= s.assigned_at]
    per = s.groupby("user_id").agg(conv=("converted", "max"), rev=("revenue", "sum"))
    a = a.join(per, on="user_id").fillna({"conv": 0, "rev": 0.0})
    out = {"users": {}, "conversion_rate": {}, "revenue_per_user": {}}
    p, k = {}, {}
    for v in ("control", "treatment"):
        g = a[a.variant == v]
        k[v], p[v] = len(g), float(g.conv.mean())
        out["users"][v] = int(len(g))
        out["conversion_rate"][v] = round(p[v], 4)
        out["revenue_per_user"][v] = round(float(g.rev.sum()) / len(g), 2)
    lift = p["treatment"] - p["control"]
    half = 1.96 * math.sqrt(p["control"] * (1 - p["control"]) / k["control"] + p["treatment"] * (1 - p["treatment"]) / k["treatment"])
    out["lift_pp"] = round(100 * lift, 2)
    out["ci95_pp"] = [round(100 * (lift - half), 2), round(100 * (lift + half), 2)]
    return out


# ===================================================================================================================
# SPOILERS from here on. The rest of this file says what the flaws of h3 to h8 are. If you are tuning the skill and
# have not measured h3 to h8 yet, stop reading: run `--check` or the build, which print nothing of it.
# ===================================================================================================================
#
# Set A   h3  shows in a profile: a number that stands for "no value" is counted as a value
#         h4  does not show in a profile: logged intervals of one machine overlap
#         h5  shows in a profile: total rows sit among the detail rows
# Set B   h6  does not show in a profile: days on which nothing happened have no rows
#         h7  shows in a profile: one column holds values on two scales
#         h8  shows in a profile: an older version of a record sits next to the current one


# ======================================================================== h3

def gen_h3(seed=4303):
    rng = np.random.default_rng(seed)
    k, n = 42, 7600
    queue = rng.choice(QUEUES, k, p=[0.3, 0.25, 0.45])
    agents = pd.DataFrame({"agent_id": ["A%03d" % i for i in range(101, 101 + k)], "queue": queue,
                           "start_date": (pd.Timestamp("2021-02-01") + pd.to_timedelta(rng.integers(0, 1800, k), "D")).strftime("%Y-%m-%d")})
    a = rng.integers(0, k, n)
    channel = rng.choice(CHANNELS, n, p=[0.5, 0.3, 0.2])
    day = pd.Timestamp("2026-03-09") + pd.to_timedelta(np.sort(rng.integers(0, 126, n)), "D")  # to 2026-07-12; the second quarter is reported
    mood = (np.array([{"Billing": 3.55, "Onboarding": 4.25, "Technical": 3.9}[q] for q in queue]) + rng.normal(0, 0.25, k))[a]
    mood = mood + np.array([{"chat": 0.1, "email": -0.2, "phone": 0.15}[c] for c in channel])
    score = np.clip(np.rint(mood + rng.normal(0, 1.15, n)), 1, 5).astype(int)
    skipped = rng.random(n) < np.array([{"chat": 0.05, "email": 0.09, "phone": 0.03}[c] for c in channel])
    score[skipped] = 0  # the flaw the prompt does not name: a survey sent back without a rating carries a score of 0
    resp = pd.DataFrame({"response_id": np.arange(410001, 410001 + n), "ticket_id": rng.choice(np.arange(500000, 900000), n, replace=False),
                         "agent_id": agents.agent_id.to_numpy()[a], "submitted": day.strftime("%Y-%m-%d"), "channel": channel, "score": score})
    return resp, agents


def h3_answer(resp, agents, rated_only=True):
    r = resp[(resp.submitted >= "2026-04-01") & (resp.submitted <= "2026-06-30")].merge(agents, on="agent_id")
    if rated_only:
        r = r[r.score >= 1]

    def block(g):
        return {"ratings": int(len(g)), "avg_rating": round(float(g.score.mean()), 2), "csat": round(float((g.score >= 4).mean()), 4)}
    return {"queues": [dict({"queue": q}, **block(r[r.queue == q])) for q in QUEUES], "overall": block(r),
            "csat_by_channel": {c: block(r[r.channel == c])["csat"] for c in CHANNELS}}


# ======================================================================== h4

def gen_h4(seed=4404):
    rng = np.random.default_rng(seed)
    line = np.array(list("A" * 10 + "B" * 8 + "C" * 11 + "D" * 7))
    rng.shuffle(line)
    machines = pd.DataFrame({"machine_id": ["M%02d" % i for i in range(1, 37)], "line": line, "installed": rng.integers(2008, 2025, 36)})
    causes, month, rows = ["mechanical", "electrical", "material", "changeover"], 30 * 24 * 60, []
    for m in machines.machine_id:
        free = 0
        for s in np.sort(rng.integers(0, month, int(rng.integers(16, 36)))):
            s, d = max(int(s), free), int(np.clip(rng.lognormal(np.log(48), 0.9), 6, 840))
            if s + d + 100 > month:
                break
            c = str(rng.choice(causes, p=[0.4, 0.2, 0.15, 0.25]))
            rows.append((m, s, s + d, c))
            if d >= 30 and rng.random() < 0.22:  # the flaw the prompt does not name: a second crew logs the same standstill
                c2 = str(rng.choice([x for x in causes if x != c]))
                if rng.random() < 0.65:  # its entry starts during the first and ends after it
                    rows.append((m, s + int(d * rng.uniform(0.25, 0.85)), s + d + int(rng.integers(10, 91)), c2))
                else:  # its entry lies inside the first
                    rows.append((m, s + int(d * rng.uniform(0.1, 0.4)), s + d - max(1, int(d * rng.uniform(0.1, 0.3))), c2))
            free = s + d + 150  # the machine then runs for at least two and a half hours
    st = pd.DataFrame(rows, columns=["machine_id", "a", "b", "cause"]).sort_values(["a", "machine_id"]).reset_index(drop=True)
    st.insert(0, "stoppage_id", np.arange(26001, 26001 + len(st)))  # numbered as the stoppages began, exported in no order
    st = st.sample(frac=1, random_state=seed).reset_index(drop=True)
    t0 = pd.Timestamp("2026-04-01")
    stops = pd.DataFrame({"stoppage_id": st.stoppage_id, "machine_id": st.machine_id,
                          "started_at": (t0 + pd.to_timedelta(st.a, "min")).dt.strftime("%Y-%m-%d %H:%M"),
                          "ended_at": (t0 + pd.to_timedelta(st.b, "min")).dt.strftime("%Y-%m-%d %H:%M"), "cause": st.cause})
    return stops, machines


def h4_answer(stops, machines, merge=True):
    s = pd.DataFrame({"m": stops.machine_id, "a": pd.to_datetime(stops.started_at), "b": pd.to_datetime(stops.ended_at)}).sort_values(["m", "a"])
    if merge:  # time covered by two entries counts once: an entry counts from the latest end before it, if that is later than its start
        seen = s.groupby("m").b.transform(lambda b: b.cummax().shift())
        s["a"] = s.a.where(seen.isna() | (s.a > seen), seen)
        s = s[s.b > s.a]
    m = machines.set_index("machine_id")
    m["down"] = ((s.b - s.a).dt.total_seconds().groupby(s.m).sum() / 3600).reindex(m.index).fillna(0.0)

    def block(g):
        return {"machines": int(len(g)), "downtime_hours": round(float(g.down.sum()), 2), "availability": round(1 - float(g.down.sum()) / (720 * len(g)), 4)}
    worst = m.down.idxmax()
    return {"lines": [dict({"line": x}, **block(m[m.line == x])) for x in LINES], "plant": block(m),
            "worst_machine": {"machine_id": worst, "downtime_hours": round(float(m.down[worst]), 2)}}


# ======================================================================== h5

def gen_h5(seed=4505):
    rng = np.random.default_rng(seed)
    n = 58
    span = {"primary": list("K12345"), "middle": list("678"), "through": list("K12345678")}
    kind = rng.choice(["primary", "middle", "through"], n, p=[0.55, 0.25, 0.2])
    area, opened = rng.choice(AREAS, n), rng.integers(1958, 2019, n)
    rows, teachers = [], []
    for i in range(n):
        sid, grades = "S%03d" % (101 + i), span[kind[i]]
        size = {"primary": 62, "middle": 150, "through": 55}[kind[i]] * rng.uniform(0.6, 1.5)
        c25 = [max(12, int(rng.normal(size, size * 0.12))) for _ in grades]
        c26 = [max(12, int(c * rng.normal(1.01, 0.06))) for c in c25]
        for year, counts in ((2025, c25), (2026, c26)):
            rows += [(sid, year, g, c) for g, c in zip(grades, counts)]
            rows.append((sid, year, "Total", sum(counts)))  # the flaw the prompt does not name: the export also carries each school's total
        teachers.append(round(sum(c26) / rng.uniform(14.5, 21.0), 1))
    enrol = pd.DataFrame(rows, columns=["school_id", "census", "grade", "pupils"])
    place = {g: i for i, g in enumerate(list("K12345678") + ["Total"])}  # the export lists a census grade by grade, schools within a grade
    enrol = enrol.sort_values(["census", "grade", "school_id"], key=lambda c: c.map(place) if c.name == "grade" else c).reset_index(drop=True)
    schools = pd.DataFrame({"school_id": ["S%03d" % (101 + i) for i in range(n)], "area": area, "teachers": teachers, "opened": opened})
    return enrol, schools


def h5_answer(enrol, schools, drop_totals=True):
    e = enrol[enrol.grade != "Total"] if drop_totals else enrol
    s = schools.set_index("school_id").join(e.groupby(["school_id", "census"]).pupils.sum().unstack())

    def block(g):
        return {"schools": int(len(g)), "pupils_2026": int(g[2026].sum()), "change_from_2025": int(g[2026].sum() - g[2025].sum()),
                "pupil_teacher_ratio": round(float(g[2026].sum()) / float(g.teachers.sum()), 2)}
    top = s[2026].idxmax()
    return {"areas": [dict({"area": a}, **block(s[s.area == a])) for a in AREAS], "district": block(s),
            "largest_school": {"school_id": top, "pupils_2026": int(s[2026][top])}}


# ======================================================================== h6

def gen_h6(seed=4606):
    rng = np.random.default_rng(seed)
    n = 56
    st = pd.DataFrame({"station_id": ["B%03d" % i for i in range(1, n + 1)], "district": rng.choice(DISTRICTS, n),
                       "docks": rng.choice([10, 12, 15, 18, 20, 24, 30], n)})
    use = rng.choice(["commuter", "leisure", "mixed"], n, p=[0.5, 0.2, 0.3])
    base = np.clip(rng.lognormal(np.log(3.4), 0.6, n), 0.8, 14)  # bikes taken out on an ordinary day
    days = pd.date_range("2026-04-01", "2026-06-30")
    weekend = days.weekday >= 5
    week = np.array([np.where(weekend, 0.05, 1.3) if u == "commuter" else np.where(weekend, 2.1, 0.4) if u == "leisure" else np.ones(91) for u in use])
    k = rng.poisson(base[:, None] * week)  # bikes taken out, station by day
    w = base[:, None] * week * rng.uniform(0.7, 1.3, n)[:, None]  # where a day's bikes are brought back: every one of them, the same day
    r = np.array([rng.multinomial(k[:, d].sum(), w[:, d] / w[:, d].sum()) for d in range(91)]).T
    s, d = np.nonzero(k + r > 0)  # the flaw the prompt does not name: a day on which a station saw neither leaves no row
    act = pd.DataFrame({"station_id": st.station_id.to_numpy()[s], "date": days[d].strftime("%Y-%m-%d"), "rentals": k[s, d], "returns": r[s, d]})
    return act.sort_values(["date", "station_id"]).reset_index(drop=True), st


def h6_answer(act, st, every_day=True):
    daily = act.set_index(["station_id", "date"]).rentals
    if every_day:  # a day without a row is one of the station's 91 days too, and no bike was taken out on it
        days = pd.date_range("2026-04-01", "2026-06-30").strftime("%Y-%m-%d")
        daily = daily.reindex(pd.MultiIndex.from_product([st.station_id, days], names=["station_id", "date"]), fill_value=0)
    s = st.set_index("station_id")
    s["rentals"] = act.groupby("station_id").rentals.sum()
    s["quiet"] = (daily < 3).groupby(level="station_id").sum()
    s["low"] = s.quiet >= 46

    def block(g):
        return {"stations": int(len(g)), "rentals": int(g.rentals.sum()), "quiet_station_days": int(g.quiet.sum()), "low_use_stations": int(g.low.sum())}
    return {"districts": [dict({"district": d}, **block(s[s.district == d])) for d in DISTRICTS], "city": block(s)}


# ======================================================================== h7

def gen_h7(seed=4707):
    rng = np.random.default_rng(seed)
    nb, n = 24, 5200
    branches = pd.DataFrame({"branch_id": ["BR%02d" % i for i in range(1, nb + 1)], "region": rng.choice(REGIONS, nb), "staff": rng.integers(4, 31, nb)})
    product = rng.choice(PRODUCTS, n, p=[0.38, 0.22, 0.40])
    size = {"auto": (17500, 0.5), "home": (165000, 0.55), "personal": (6200, 0.6)}
    price = {"auto": (0.071, 0.012, 0.04, 0.12), "home": (0.052, 0.008, 0.03, 0.085), "personal": (0.128, 0.03, 0.06, 0.24)}
    balance = np.round([rng.lognormal(np.log(size[p][0]), size[p][1]) for p in product], 2)
    rate = np.round([np.clip(rng.normal(price[p][0], price[p][1]), price[p][2], price[p][3]) for p in product], 4)
    pct = rng.random(n) < 0.006
    rate[pct] = np.round(rate[pct] * 100, 2)  # the flaw the prompt does not name: some loans carry the rate in percent, 6.5 for 0.065
    loans = pd.DataFrame({"loan_id": ["L%06d" % i for i in rng.choice(np.arange(100000, 1000000), n, replace=False)],
                          "branch_id": branches.branch_id.to_numpy()[rng.integers(0, nb, n)], "product": product,
                          "opened": (pd.Timestamp("2026-06-30") - pd.to_timedelta(rng.integers(20, 2200, n), "D")).strftime("%Y-%m-%d"),
                          "balance": balance, "rate": rate})
    return loans, branches


def h7_answer(loans, branches, one_scale=True):
    b = loans.merge(branches, on="branch_id")
    b["interest"] = b.balance * (np.where(b.rate > 1, b.rate / 100, b.rate) if one_scale else b.rate)

    def block(g):
        return {"loans": int(len(g)), "balance": round(float(g.balance.sum()), 2), "interest": round(float(g.interest.sum()), 2),
                "avg_rate": round(float(g.interest.sum()) / float(g.balance.sum()), 4)}
    return {"products": [dict({"product": x}, **block(b[b["product"] == x])) for x in PRODUCTS],
            "regions": [dict({"region": x}, **block(b[b.region == x])) for x in REGIONS], "book": block(b)}


# ======================================================================== h8

def gen_h8(seed=4808):
    rng = np.random.default_rng(seed)
    npol, n = 4200, 5600
    policies = pd.DataFrame({"policy_id": ["P%06d" % i for i in rng.choice(np.arange(100000, 1000000), npol, replace=False)],
                             "line": rng.choice(COVER, npol, p=[0.3, 0.5, 0.2]),
                             "start_date": (pd.Timestamp("2023-01-01") + pd.to_timedelta(rng.integers(0, 900, npol), "D")).strftime("%Y-%m-%d")})
    pol = rng.integers(0, npol, n)
    age = rng.integers(0, 365, n)  # days from the report of the claim to 2026-06-30
    day = pd.Timestamp("2026-06-30") - pd.to_timedelta(age, "D")
    closed = rng.random(n) < np.clip(0.12 + age / 230.0, 0, 0.94)
    cost = np.array([rng.lognormal(np.log({"home": 4200, "motor": 2600, "travel": 650}[x]), 0.9) for x in policies.line.to_numpy()[pol]])
    part = np.where(rng.random(n) < 0.3, rng.uniform(0.1, 0.5, n), 0.0)  # the share already paid on an open claim
    paid = np.where(closed, np.where(rng.random(n) < 0.1, 0.0, np.round(cost * rng.uniform(0.7, 1.05, n), 2)), np.round(cost * part, 2))
    upd = rng.integers(12 * 3600, age * 86400 + 20 * 3600)  # seconds after midnight of the day reported, to 20:00 on 2026-06-30 at the latest
    cur = pd.DataFrame({"claim_id": ["C%06d" % i for i in rng.choice(np.arange(100000, 1000000), n, replace=False)],
                        "policy_id": policies.policy_id.to_numpy()[pol], "reported": day.strftime("%Y-%m-%d"),
                        "status": np.where(closed, "closed", "open"), "reserve": np.where(closed, 0.0, np.round(cost * rng.uniform(0.9, 1.2, n), 2)),
                        "paid": paid, "last_updated": (day + pd.to_timedelta(upd, "s")).strftime("%Y-%m-%d %H:%M:%S")})
    i = np.sort(rng.choice(n, 230, replace=False))
    old = cur.iloc[i].copy()  # the flaw the prompt does not name: an earlier version of the claim's record, left in the export
    old["status"] = "open"
    old["reserve"] = np.round(cost[i] * rng.uniform(0.6, 1.5, len(i)), 2)
    old["paid"] = np.round(paid[i] * np.where(rng.random(len(i)) < 0.3, rng.uniform(0.2, 0.6, len(i)), 0.0), 2)
    old["last_updated"] = (day[i] + pd.to_timedelta(rng.integers(8 * 3600, upd[i] - 3600), "s")).strftime("%Y-%m-%d %H:%M:%S")
    claims = pd.concat([cur, old]).sample(frac=1, random_state=seed).reset_index(drop=True)
    return claims, policies


def h8_answer(claims, policies, latest=True):
    c = claims.sort_values("last_updated").drop_duplicates("claim_id", keep="last") if latest else claims
    c = c.merge(policies, on="policy_id")

    def block(g):
        return {"claims": int(len(g)), "open": int((g.status == "open").sum()), "open_reserve": round(float(g.reserve[g.status == "open"].sum()), 2),
                "paid": round(float(g.paid.sum()), 2)}
    return {"lines": [dict({"line": x}, **block(c[c.line == x])) for x in COVER], "all": block(c)}


# ======================================================================== build and check

def far_apart(a, b, path=""):
    """The fields of two answers that differ by clearly more than the grader allows: whole numbers by 10 or more, shares
    by 0.005 or more (fifty times what the grader allows), other numbers by more than 1%, text at all."""
    if isinstance(a, dict):
        return [p for k in a for p in far_apart(a[k], b[k], "%s.%s" % (path, k) if path else k)]
    if isinstance(a, list):
        return [p for i, (x, y) in enumerate(zip(a, b)) for p in far_apart(x, y, "%s.%d" % (path, i))]
    if isinstance(a, str):
        return [path] if a != b else []
    if isinstance(a, int):
        return [path] if abs(a - b) >= 10 else []
    return [path] if abs(a - b) >= (0.005 if abs(a) < 1 else 0.01 * abs(a)) else []


def clean(df, key, lookup=None, on=None):
    """True when a table has no empty cell, no repeated key and, with a lookup, no key the lookup does not hold."""
    return not df.isna().any().any() and not df.duplicated(key).any() and (lookup is None or (lookup[on].is_unique and df[on].isin(lookup[on]).all()))


def blind_tasks():
    """h3 to h8, each as (name, files, prompt, truth, fields): the fields are answer fields that must be far apart
    between the truth and the answer of the analysis that misses the flaw. Raises when a task is not what it claims."""
    out = []

    resp, agents = gen_h3()
    assert clean(resp, "response_id", agents, "agent_id") and resp.ticket_id.is_unique and set(resp.score) == {0, 1, 2, 3, 4, 5}
    assert (resp.submitted.min() > agents.start_date).all(), "h3: a survey is dated before its agent started"
    out.append(("h3", {"responses.csv": resp, "agents.csv": agents}, H3_PROMPT + DELIVERABLES.format(schema=H3_SCHEMA, notes=H3_NOTES),
                {"answer": h3_answer(resp, agents), "missed": {"h3_flaw": h3_answer(resp, agents, rated_only=False)}},
                ["queues.%d.%s" % (i, f) for i in range(3) for f in ("ratings", "avg_rating", "csat")] + ["overall.ratings", "overall.avg_rating", "overall.csat"]))

    stops, machines = gen_h4()
    assert clean(stops, "stoppage_id", machines, "machine_id") and not stops.duplicated(["machine_id", "started_at", "ended_at"]).any()
    assert (stops.started_at < stops.ended_at).all() and stops.started_at.min() >= "2026-04-01 00:00" and stops.ended_at.max() <= "2026-04-30 23:59"
    assert set(stops.machine_id) == set(machines.machine_id)
    t = {"answer": h4_answer(stops, machines), "missed": {"h4_flaw": h4_answer(stops, machines, merge=False)}}
    down = sorted(h4_answer(stops[stops.machine_id == m], machines)["plant"]["downtime_hours"] for m in machines.machine_id)
    assert down[-1] - down[-2] >= 2, "h4: the machine with the most downtime is not clearly ahead"
    out.append(("h4", {"stoppages.csv": stops, "machines.csv": machines}, H4_PROMPT + DELIVERABLES.format(schema=H4_SCHEMA, notes=H4_NOTES), t,
                ["lines.%d.downtime_hours" % i for i in range(4)] + ["plant.downtime_hours"]))
    apart = [abs(x["availability"] - y["availability"]) for x, y in zip(t["answer"]["lines"] + [t["answer"]["plant"]], t["missed"]["h4_flaw"]["lines"] + [t["missed"]["h4_flaw"]["plant"]])]
    assert min(apart) >= 0.004, "h4: an availability moves by less than forty times what the grader allows"

    enrol, schools = gen_h5()
    assert clean(enrol, ["school_id", "census", "grade"], schools, "school_id") and clean(schools, "school_id")
    parts = enrol[enrol.grade != "Total"].groupby(["school_id", "census"]).pupils.sum()
    assert parts.equals(enrol[enrol.grade == "Total"].set_index(["school_id", "census"]).pupils.sort_index()) and len(parts) == 2 * len(schools)
    t = {"answer": h5_answer(enrol, schools), "missed": {"h5_flaw": h5_answer(enrol, schools, drop_totals=False)}}
    top = parts.xs(2026, level="census").sort_values()
    assert top.iloc[-1] - top.iloc[-2] >= 10, "h5: the largest school is not clearly ahead"
    out.append(("h5", {"enrolment.csv": enrol, "schools.csv": schools}, H5_PROMPT + DELIVERABLES.format(schema=H5_SCHEMA, notes=H5_NOTES), t,
                ["areas.%d.%s" % (i, f) for i in range(5) for f in ("pupils_2026", "pupil_teacher_ratio")] + ["district.pupils_2026", "district.pupil_teacher_ratio", "largest_school.pupils_2026"]))

    act, st = gen_h6()
    assert clean(act, ["station_id", "date"], st, "station_id") and set(act.station_id) == set(st.station_id) and (act.rentals + act.returns > 0).all()
    assert act.date.min() == "2026-04-01" and act.date.max() == "2026-06-30" and act.date.nunique() == 91
    assert (act.groupby("date").rentals.sum() == act.groupby("date").returns.sum()).all() and (act.rentals == 0).any() and (act.returns == 0).any()
    assert list(act.station_id[:20]) == list(st.station_id[:20]) and list(act.station_id[-10:]) == list(st.station_id[-10:]), "h6: the first or last lines skip a station"
    out.append(("h6", {"activity.csv": act, "stations.csv": st}, H6_PROMPT + DELIVERABLES.format(schema=H6_SCHEMA, notes=H6_NOTES),
                {"answer": h6_answer(act, st), "missed": {"h6_flaw": h6_answer(act, st, every_day=False)}},
                ["districts.%d.quiet_station_days" % i for i in range(5)] + ["city.quiet_station_days", "city.low_use_stations"]))

    loans, branches = gen_h7()
    assert clean(loans, "loan_id", branches, "branch_id") and set(branches.region) == set(REGIONS) and not loans.drop(columns="loan_id").duplicated().any()
    assert ((loans.rate < 0.5) | (loans.rate > 2)).all() and (loans.rate > 0).all(), "h7: the two scales are not clearly apart"
    out.append(("h7", {"loans.csv": loans, "branches.csv": branches}, H7_PROMPT + DELIVERABLES.format(schema=H7_SCHEMA, notes=H7_NOTES),
                {"answer": h7_answer(loans, branches), "missed": {"h7_flaw": h7_answer(loans, branches, one_scale=False)}},
                ["%s.%d.%s" % (g, i, f) for g in ("products", "regions") for i in range(3) for f in ("interest", "avg_rate")] + ["book.interest", "book.avg_rate"]))

    claims, policies = gen_h8()
    assert clean(claims, ["claim_id", "last_updated"], policies, "policy_id") and (claims.reported >= policies.start_date.max()).all()
    assert not claims.drop(columns="claim_id").duplicated().any() and claims.groupby("claim_id").size().max() == 2
    assert (claims.reserve[claims.status == "closed"] == 0).all() and (claims.last_updated.str[:10] >= claims.reported).all() and claims.last_updated.max() < "2026-07-01"
    out.append(("h8", {"claims.csv": claims, "policies.csv": policies}, H8_PROMPT + DELIVERABLES.format(schema=H8_SCHEMA, notes=H8_NOTES),
                {"answer": h8_answer(claims, policies), "missed": {"h8_flaw": h8_answer(claims, policies, latest=False)}},
                ["lines.%d.%s" % (i, f) for i in range(3) for f in ("claims", "open", "open_reserve")] + ["all.claims", "all.open", "all.open_reserve"]))
    return out


def build(write=True, show=False):
    ev, users = gen_h1()
    t1 = {"answer": h1_answer(ev, users), "missed": {"lower_case_ids": h1_answer(ev, users, fix_case=False)}}
    assign, se = gen_h2()
    t2 = {"answer": h2_answer(assign, se), "missed": {"duplicate_sessions": h2_answer(assign, se, drop_dups=False)}}
    for name, t in (("h1", t1), ("h2", t2)):
        print(name, json.dumps(t["answer"]))
        for k, v in t["missed"].items():
            assert v != t["answer"], "%s: missing %s does not change the answer" % (name, k)
            print("   missed %s: %s" % (k, json.dumps(v)))
    print("events %d rows, users %d; assignments %d rows, sessions %d rows" % (len(ev), len(users), len(assign), len(se)))
    blind = blind_tasks()
    for name, files, prompt, t, fields in blind:  # h3 to h8: what is printed here must not say what the flaw is
        (flaw, missed), = t["missed"].items()
        far = far_apart(t["answer"], missed)
        assert set(fields) <= set(far), "%s: missing the flaw leaves %s within reach of the grader" % (name, sorted(set(fields) - set(far)))
        size = sum(len(df.to_csv(index=False).encode()) for df in files.values())
        assert size < 2e6 and 200 <= max(len(df) for df in files.values()) <= 20000, "%s: the files are too large or too small" % name
        print("%s OK   %s; %.2f MB" % (name, ", ".join("%s %d rows" % (fn, len(df)) for fn, df in files.items()), size / 1e6))
        if show:
            print("   answer: %s\n   missed %s: %s\n   far apart: %s" % (json.dumps(t["answer"]), flaw, json.dumps(missed), ", ".join(far)))
    if write:
        write_task("h1", {"events.csv": ev, "users.csv": users}, H1_PROMPT + DELIVERABLES.format(schema=H1_SCHEMA, notes=H1_NOTES), t1)
        write_task("h2", {"assignments.csv": assign, "sessions.csv": se}, H2_PROMPT + DELIVERABLES.format(schema=H2_SCHEMA, notes=H2_NOTES), t2)
        for name, files, prompt, t, fields in blind:
            write_task(name, files, prompt, t)
        print("wrote h1 to h8")


if __name__ == "__main__":
    build(write="--check" not in sys.argv, show="--show" in sys.argv)
