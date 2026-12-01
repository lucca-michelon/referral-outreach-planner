"""Select the clients to ask for referrals and decide the order.

Rule 1 - who: the clients that together hold 80% of each advisor's AUM.
Bigger clients tend to have a closer relationship with the advisor, so they
are the most likely to refer friends and family.

Rule 2 - order: inside that group, start with the smallest and finish with the
largest. The advisor practices the referral conversation with lower-stakes
clients first and reaches the top of the book already confident.
"""

from __future__ import annotations

import pandas as pd


def pareto_clients(book: pd.DataFrame, threshold: float = 0.80) -> pd.DataFrame:
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be in (0, 1]")
    out = []
    for advisor, g in book.groupby("advisor", sort=True):
        g = g.sort_values("aum", ascending=False).copy()
        total = g["aum"].sum()
        g["aum_share"] = g["aum"] / total
        g["cum_share"] = g["aum_share"].cumsum()
        # Keep every client up to and including the one that crosses the threshold
        prev = g["cum_share"].shift(fill_value=0)
        g = g[prev < threshold]
        g["aum_rank"] = range(1, len(g) + 1)              # 1 = largest client
        g = g.sort_values("aum", ascending=True)          # rule 2: smallest first
        g["contact_order"] = range(1, len(g) + 1)
        out.append(g)
    return pd.concat(out, ignore_index=True)


def pareto_summary(book: pd.DataFrame, pareto: pd.DataFrame) -> pd.DataFrame:
    total = book.groupby("advisor").agg(clients=("client_id", "count"), aum=("aum", "sum"))
    sel = pareto.groupby("advisor").agg(pareto_clients=("client_id", "count"), pareto_aum=("aum", "sum"))
    s = total.join(sel)
    s["pct_clients"] = s["pareto_clients"] / s["clients"]
    s["pct_aum"] = s["pareto_aum"] / s["aum"]
    return s
