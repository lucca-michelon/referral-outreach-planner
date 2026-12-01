"""Turn the ordered client list into a monthly call plan.

Every selected client gets a first referral ask within the year, spread evenly
across the months in the contact order. After the first ask, the client is
approached again every `follow_up_every` months.
"""

from __future__ import annotations

import pandas as pd


def build_schedule(pareto: pd.DataFrame, start: str = "2027-01", months: int = 12,
                   follow_up_every: int = 3, weeks_per_month: int = 4) -> pd.DataFrame:
    start_p = pd.Period(start, freq="M")
    rows = []
    for advisor, g in pareto.groupby("advisor", sort=True):
        g = g.sort_values("contact_order")
        n = len(g)
        for idx, (_, c) in enumerate(g.iterrows()):
            first = idx * months // n                      # month offset 0..months-1
            week = 1 + idx % weeks_per_month
            offset, touch = first, 1
            while offset < months:
                rows.append({
                    "advisor": advisor,
                    "month": str(start_p + offset),
                    "week": week,
                    "client_id": c["client_id"],
                    "aum": c["aum"],
                    "aum_rank": c["aum_rank"],
                    "touch": touch,
                    "type": "first ask" if touch == 1 else "follow-up",
                })
                offset += follow_up_every
                touch += 1
    sched = pd.DataFrame(rows)
    return sched.sort_values(["advisor", "month", "week", "aum"]).reset_index(drop=True)


def monthly_load(schedule: pd.DataFrame) -> pd.DataFrame:
    return (schedule.pivot_table(index="month", columns="type", values="client_id", aggfunc="count")
            .fillna(0).astype(int))
