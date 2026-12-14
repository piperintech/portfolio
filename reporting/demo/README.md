# Staff metrics: from 3 days to 2 hours

A working demo of the monthly staff performance reporting I took ownership of at SNAP Insurance, rebuilt on **synthetic data**. The people, teams and numbers here are invented. The method is the real one.

Case study: [piperintech.github.io/portfolio/reporting](https://piperintech.github.io/portfolio/reporting/)

## What it does

Every month, raw exports from the claims system and the phone system become one finished report for leadership. Before, that took about **3 days** of manual work. Now it takes about **2 hours**, and most of that is a person reading the Checks sheet.

```mermaid
flowchart LR
  A[Claims system export] --> D[build_report.py]
  B[Phone system export] --> D
  C[Staff roster] --> D
  D --> E{Checks}
  E -->|PASS| F[Excel report<br>Summary · Claims · Service]
  E -->|REVIEW| G[Checks sheet<br>rows set aside, with reasons]
  F --> H[SharePoint / Power BI]
```

## The rule

No number reaches the report unless a check can explain it. Bad rows are never dropped silently. They are set aside and listed on the Checks sheet, so a person decides what happens to them.

This month's demo data has three planted problems, and the checks catch all three:

| Check | Result |
|---|---|
| No duplicate claim rows | REVIEW: 1 duplicate set aside |
| Every claim maps to a person on the roster | REVIEW: 1 claim by someone not on the roster |
| No impossible call durations | REVIEW: 1 call with a negative handle time |
| No claim closed before it opened | PASS |
| Claims on report = clean claims in export | PASS |
| Calls on report = clean calls in export | PASS |
| Everyone on the roster has activity | PASS |

## Run it

```bash
pip install pandas openpyxl matplotlib
python generate_fake_data.py      # writes a synthetic month to ./data
python build_report.py 2026-11    # writes the report and chart to ./output
```

## Output

- `output/staff_metrics_2026-11.xlsx`: Summary, Claims, Service and Checks sheets
- `output/dashboard_2026-11.png`: the one-page view for leadership

![Dashboard](output/dashboard_2026-11.png)

## Stack

Python (pandas, openpyxl, matplotlib) · Excel · SharePoint · Power BI
