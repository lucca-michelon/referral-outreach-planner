"""Charts and a Markdown summary for the outreach plan."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402
import pandas as pd  # noqa: E402

from .funnel import Funnel  # noqa: E402
from .schedule import monthly_load  # noqa: E402

BLUE, ORANGE, GRAY = "#2563eb", "#f59e0b", "#9ca3af"


def brl(x: float) -> str:
    return f"R$ {x/1e6:,.1f}M" if abs(x) >= 1e6 else f"R$ {x/1e3:,.0f}k"


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)


def chart_pareto(book: pd.DataFrame, path: Path, threshold: float):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for advisor, g in book.groupby("advisor"):
        a = g["aum"].sort_values(ascending=False)
        x = (pd.Series(range(1, len(a) + 1)) / len(a)) * 100
        y = a.cumsum().values / a.sum() * 100
        ax.plot(x, y, lw=1.8, label=advisor)
    ax.axhline(threshold * 100, color=GRAY, ls="--", lw=1)
    ax.text(99, threshold * 100 + 1.5, f"{threshold:.0%} of AUM", ha="right", fontsize=8, color="#4b5563")
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_xlabel("Share of clients (largest first)")
    ax.set_ylabel("Share of AUM")
    _style(ax, "Few clients hold most of each book")
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def chart_load(schedule: pd.DataFrame, path: Path):
    load = monthly_load(schedule)
    fig, ax = plt.subplots(figsize=(7, 3.2))
    bottom = None
    for col, color in [("first ask", BLUE), ("follow-up", ORANGE)]:
        if col in load:
            ax.bar(load.index, load[col], bottom=bottom, color=color, label=col)
            bottom = load[col] if bottom is None else bottom + load[col]
    ax.tick_params(axis="x", rotation=45, labelsize=8)
    _style(ax, "Referral asks per month, all advisors")
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def chart_funnel(proj: pd.DataFrame, path: Path):
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.bar(proj.index, proj["new_money"] / 1e6, color=BLUE, alpha=0.35, label="New money in the month")
    ax.plot(proj.index, proj["new_money_cum"] / 1e6, color=BLUE, lw=2.2, marker="o", ms=3, label="Cumulative")
    ax.set_ylabel("R$ million")
    ax.tick_params(axis="x", rotation=45, labelsize=8)
    _style(ax, "Projected new money from referrals")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def write(out: Path, book, pareto, summary, schedule, proj, by_adv, f: Funnel, threshold: float,
          follow_up: int = 3) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    chart_pareto(book, out / "pareto.svg", threshold)
    chart_load(schedule, out / "monthly_load.svg")
    chart_funnel(proj, out / "projection.svg")
    schedule.to_csv(out / "schedule.csv", index=False)

    rows = "\n".join(
        f"| {adv} | {r.clients:.0f} | {r.pareto_clients:.0f} ({r.pct_clients:.0%}) | {r.pct_aum:.0%} | "
        f"{by_adv.loc[adv, 'calls']:.0f} | {by_adv.loc[adv, 'new_accounts']:.1f} | {brl(by_adv.loc[adv, 'new_money'])} |"
        for adv, r in summary.iterrows()
    )
    first = schedule[schedule["type"] == "first ask"]
    sample = first[first["advisor"] == first["advisor"].iloc[0]].head(6)
    sample_rows = "\n".join(
        f"| {r.month} | W{r.week} | {r.client_id} | {brl(r.aum)} | #{r.aum_rank} |" for r in sample.itertuples()
    )
    largest = first[first["advisor"] == first["advisor"].iloc[0]].sort_values("aum_rank").iloc[0]
    assumptions = "\n".join(f"| `{k}` | {v:,.2f} |" if isinstance(v, float) and v < 10 else f"| `{k}` | {brl(v)} |"
                            for k, v in f.as_dict().items())

    steady = len(pareto) / follow_up
    per_adv = steady / len(summary)
    per_week = per_adv / 4.33
    md = f"""# Referral outreach plan

Start: **{schedule['month'].min()}** · Horizon: **{schedule['month'].nunique()} months** · Advisors: **{len(summary)}**

## Who gets asked

Clients that together hold **{threshold:.0%} of each advisor's AUM**.

| Advisor | Clients | Selected | Share of AUM covered | Asks in the year | Expected new accounts | Expected new money |
|---|---:|---:|---:|---:|---:|---:|
{rows}

![pareto](pareto.svg)

## In what order

Smallest selected client first, largest last, so the advisor gets practice before reaching the top of the book.
First weeks for **{sample.iloc[0]['advisor']}**:

| Month | Week | Client | AUM | Size rank in book |
|---|---|---|---:|---:|
{sample_rows}

Their largest client ({largest['client_id']}, {brl(largest['aum'])}) gets the first ask in **{largest['month']}**.

## When

Each selected client gets one first ask within the year and a follow-up every {follow_up} months after that.
Year one is a ramp-up: follow-ups pile up as more clients get their first ask. From the last quarter on, the plan
runs at its steady pace of **~{steady:.0f} asks per month across the team, about {per_adv:.0f} per advisor ({per_week:.0f} per week)**.

![load](monthly_load.svg)

## Expected result

Total over the horizon: **{proj['calls'].sum():.0f} asks → {proj['referrals'].sum():.0f} referrals → {proj['meetings'].sum():.0f} meetings → {proj['new_accounts'].sum():.1f} new accounts → {brl(proj['new_money'].sum())}**.

![projection](projection.svg)

### Funnel assumptions

| Parameter | Value |
|---|---:|
{assumptions}

<sub>Rates are illustrative. Calibrate them with your own office's conversion history.</sub>
"""
    path = out / "summary.md"
    path.write_text(md, encoding="utf-8")
    return path
