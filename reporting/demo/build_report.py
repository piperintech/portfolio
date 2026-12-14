"""Build the monthly Claims & Service staff metrics report.

Input:  the month's raw exports in ./data (claims system, phone system, roster)
Output: ./output/staff_metrics_<month>.xlsx  (Summary, Claims, Service, Checks)
        ./output/dashboard_<month>.png      (one-page chart for leadership)

The rule: no number reaches the report unless a check can explain it.
Bad rows are not silently dropped; they are set aside and listed on the
Checks sheet so a person can decide what to do with them.

All data in this demo is synthetic.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

MONTH = sys.argv[1] if len(sys.argv) > 1 else "2026-11"
HERE = Path(__file__).parent
DATA, OUT = HERE / "data", HERE / "output"
OUT.mkdir(exist_ok=True)

roster = pd.read_csv(DATA / "roster.csv")
claims_raw = pd.read_csv(DATA / f"claims_export_{MONTH}.csv", parse_dates=["opened", "closed"])
calls_raw = pd.read_csv(DATA / f"calls_export_{MONTH}.csv", parse_dates=["date"])

checks = []  # (check, status, detail)


def check(name, ok, detail):
    checks.append((name, "PASS" if ok else "REVIEW", detail))


# ---------- clean, but never silently ----------
dupes = claims_raw[claims_raw.duplicated(keep="first")]
check("No duplicate claim rows", dupes.empty,
      f"{len(dupes)} duplicate row(s) set aside: {', '.join(dupes.claim_id)}" if len(dupes) else "0 duplicates")
claims = claims_raw.drop_duplicates()

unknown = claims[~claims.adjuster.isin(roster.staff)]
check("Every claim maps to a person on the roster", unknown.empty,
      f"{len(unknown)} claim(s) by unknown staff: {', '.join(unknown.adjuster.unique())}" if len(unknown) else "All mapped")
claims = claims[claims.adjuster.isin(roster.staff)]

bad_time = calls_raw[calls_raw.handle_seconds <= 0]
check("No impossible call durations", bad_time.empty,
      f"{len(bad_time)} call(s) with handle time ≤ 0 set aside" if len(bad_time) else "All durations valid")
calls = calls_raw[calls_raw.handle_seconds > 0]

bad_close = claims[claims.closed.notna() & (claims.closed < claims.opened)]
check("No claim closed before it opened", bad_close.empty, f"{len(bad_close)} found")

# ---------- metrics ----------
claims["days_to_close"] = (claims.closed - claims.opened).dt.days
c = claims.groupby("adjuster").agg(
    claims_opened=("claim_id", "count"),
    claims_closed=("closed", "count"),
    avg_days_to_close=("days_to_close", "mean"),
    spanish_share=("language", lambda s: (s == "ES").mean()),
    reopen_rate=("reopened", "mean"),
).reset_index().rename(columns={"adjuster": "staff"})
c["close_rate"] = c.claims_closed / c.claims_opened

s = calls.groupby("agent").agg(
    calls=("date", "count"),
    avg_handle_min=("handle_seconds", lambda x: x.mean() / 60),
    first_contact_resolution=("resolved_first_contact", "mean"),
).reset_index().rename(columns={"agent": "staff"})

c = roster.merge(c, on="staff").query("department == 'Claims'")
s_all = roster.merge(s, on="staff", how="left")
svc = s_all.query("department == 'Service'")

# ---------- reconciliation ----------
check("Claims on report = clean claims in export",
      int(c.claims_opened.sum()) == len(claims),
      f"report {int(c.claims_opened.sum())} vs export {len(claims)}")
check("Calls on report = clean calls in export",
      int(s_all.calls.sum()) == len(calls),
      f"report {int(s_all.calls.sum())} vs export {len(calls)}")
missing = roster[~roster.staff.isin(s.staff)]
check("Everyone on the roster has activity", missing.empty,
      f"No activity: {', '.join(missing.staff)}" if len(missing) else "All staff active")

summary = pd.DataFrame([
    ["Claims opened", int(c.claims_opened.sum())],
    ["Claims closed", int(c.claims_closed.sum())],
    ["Avg days to close", round(claims.days_to_close.mean(), 1)],
    ["Claims in Spanish", f"{(claims.language == 'ES').mean():.0%}"],
    ["Service calls handled", int(svc.calls.sum())],
    ["First-contact resolution (Service)", f"{(calls[calls.agent.isin(svc.staff)].resolved_first_contact).mean():.0%}"],
    ["Checks needing review", sum(1 for x in checks if x[1] == "REVIEW")],
], columns=["Metric", f"November 2026"])

# ---------- write workbook ----------
xlsx = OUT / f"staff_metrics_{MONTH}.xlsx"
with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
    summary.to_excel(xw, "Summary", index=False)
    c.drop(columns="department").round(2).to_excel(xw, "Claims", index=False)
    svc.drop(columns="department").round(2).to_excel(xw, "Service", index=False)
    pd.DataFrame(checks, columns=["Check", "Status", "Detail"]).to_excel(xw, "Checks", index=False)

wb = load_workbook(xlsx)
head = PatternFill("solid", fgColor="09090B")
for ws in wb.worksheets:
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = head
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(14, max(len(str(x.value or "")) for x in col) + 2)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            h = ws.cell(1, cell.column).value or ""
            if any(k in h for k in ("rate", "share", "resolution")) and isinstance(cell.value, float):
                cell.number_format = "0%"
ws = wb["Checks"]
for row in ws.iter_rows(min_row=2):
    st = row[1]
    st.fill = PatternFill("solid", fgColor="DCFCE7" if st.value == "PASS" else "FEF3C7")
    st.alignment = Alignment(horizontal="center")
wb.save(xlsx)

# ---------- one-page dashboard ----------
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
cc = c.sort_values("claims_closed")
ax[0].barh(cc.staff, cc.claims_opened, color="#e4e4e7", label="Opened")
ax[0].barh(cc.staff, cc.claims_closed, color="#09090b", label="Closed")
ax[0].set_title("Claims · opened vs closed", loc="left", fontsize=11)
ax[0].legend(frameon=False, fontsize=8, loc="lower right")
ss = svc.sort_values("calls")
ax[1].barh(ss.staff, ss.calls, color="#09090b")
for y, (v, f) in enumerate(zip(ss.calls, ss.first_contact_resolution)):
    ax[1].text(v + 5, y, f"{f:.0%} FCR", va="center", fontsize=8, color="#52525b")
ax[1].set_title("Service · calls handled", loc="left", fontsize=11)
for a in ax:
    a.tick_params(labelsize=8)
fig.suptitle("Staff metrics · November 2026 · synthetic demo data", x=0.01, ha="left", fontsize=12, color="#52525b")
fig.tight_layout()
fig.savefig(OUT / f"dashboard_{MONTH}.png")

print(f"Report  → {xlsx}")
print(f"Chart   → {OUT / f'dashboard_{MONTH}.png'}")
for name, status, detail in checks:
    print(f"  [{status:6}] {name}: {detail}")
