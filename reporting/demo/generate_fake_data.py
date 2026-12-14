"""Generate a synthetic month of claims and service activity.

Everything here is invented: the people, the teams, the numbers.
A few problems are planted on purpose (a duplicate row, a person
missing from the roster, an impossible handle time) so the checks
in build_report.py have something real to catch.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(11)
HERE = Path(__file__).parent
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)

MONTH_START = date(2026, 11, 1)
DAYS = 30

ROSTER = [
    ("A. Rivera", "Claims", "Adjuster"),
    ("B. Chen", "Claims", "Adjuster"),
    ("C. Okafor", "Claims", "Adjuster"),
    ("D. Morales", "Claims", "Senior Adjuster"),
    ("E. Novak", "Claims", "Adjuster"),
    ("F. Duarte", "Service", "Service Rep"),
    ("G. Patel", "Service", "Service Rep"),
    ("H. Lindqvist", "Service", "Service Rep"),
    ("I. Mendes", "Service", "Lead Service Rep"),
    ("J. Arias", "Service", "Service Rep"),
]

with open(DATA / "roster.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["staff", "department", "role"])
    w.writerows(ROSTER)

# Claims system export: one row per claim touched in the month
claims = []
cid = 50000
for name, dept, role in ROSTER:
    if dept != "Claims":
        continue
    for _ in range(random.randint(38, 62)):
        cid += 1
        opened = MONTH_START + timedelta(days=random.randrange(DAYS))
        closed = ""
        if random.random() < 0.62:
            closed_d = opened + timedelta(days=random.randint(3, 40))
            if closed_d < MONTH_START + timedelta(days=DAYS):
                closed = closed_d.isoformat()
        claims.append([f"CLM-{cid}", name, opened.isoformat(), closed,
                       random.choice(["EN", "ES"]),
                       random.randint(1, 9), random.random() < 0.06])
# planted problems
claims.append(list(claims[7]))                          # exact duplicate row
claims.append(["CLM-59999", "K. Unknown", "2026-11-14", "", "EN", 2, False])  # not on roster

with open(DATA / "claims_export_2026-11.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["claim_id", "adjuster", "opened", "closed", "language", "contacts", "reopened"])
    w.writerows(claims)

# Phone system export: one row per call
calls = []
for name, dept, role in ROSTER:
    n = random.randint(260, 420) if dept == "Service" else random.randint(60, 110)
    for _ in range(n):
        d = MONTH_START + timedelta(days=random.randrange(DAYS))
        handle = max(40, int(random.gauss(330 if dept == "Service" else 520, 120)))
        calls.append([d.isoformat(), name, random.choice(["inbound", "inbound", "outbound"]),
                      handle, random.random() < 0.82])
calls.append(["2026-11-21", "G. Patel", "inbound", -15, True])  # impossible handle time

with open(DATA / "calls_export_2026-11.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "agent", "direction", "handle_seconds", "resolved_first_contact"])
    w.writerows(calls)

print(f"Wrote {len(claims)} claim rows and {len(calls)} call rows to {DATA}")
