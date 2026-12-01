"""CLI: python -m outreach_planner [--book clients.csv] [--start 2027-01] [--out output]"""

from __future__ import annotations

import argparse
from pathlib import Path

from .data import load_book, synthetic_book
from .funnel import Funnel, project, project_by_advisor
from .pareto import pareto_clients, pareto_summary
from .report import write
from .schedule import build_schedule


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Referral outreach plan for a team of financial advisors.")
    p.add_argument("--book", help="CSV with advisor, client_id, aum (default: synthetic book)")
    p.add_argument("--start", default="2027-01", help="first month, YYYY-MM")
    p.add_argument("--months", type=int, default=12)
    p.add_argument("--threshold", type=float, default=0.80, help="share of AUM to cover (default 0.80)")
    p.add_argument("--follow-up", type=int, default=3, help="months between asks (default 3)")
    p.add_argument("--out", default="output")
    a = p.parse_args(argv)

    book = load_book(a.book) if a.book else synthetic_book()
    pareto = pareto_clients(book, a.threshold)
    schedule = build_schedule(pareto, a.start, a.months, a.follow_up)
    f = Funnel()
    proj = project(schedule, f)
    path = write(Path(a.out), book, pareto, pareto_summary(book, pareto), schedule, proj,
                 project_by_advisor(schedule, f), f, a.threshold, a.follow_up)
    print(f"{len(pareto)} clients selected out of {len(book)}; {len(schedule)} asks planned.\nSummary: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
