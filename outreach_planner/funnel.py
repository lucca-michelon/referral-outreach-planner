"""Referral funnel: from planned calls to expected new money.

The default rates are illustrative placeholders. Replace them with the
conversion rates observed in your own office before using the projection.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd


@dataclass
class Funnel:
    yes_rate_first_ask: float = 0.25   # share of first asks that produce a referral
    yes_rate_follow_up: float = 0.10   # later asks convert less
    referrals_per_yes: float = 1.5     # names given when the client agrees
    meeting_rate: float = 0.40         # referral -> first meeting
    close_rate: float = 0.35           # meeting -> account opened
    avg_new_aum: float = 400_000.0     # R$ brought by each new account

    def as_dict(self) -> dict:
        return asdict(self)


def project(schedule: pd.DataFrame, f: Funnel = Funnel()) -> pd.DataFrame:
    """Expected funnel per month (all advisors combined)."""
    s = schedule.copy()
    s["yes"] = s["type"].map({"first ask": f.yes_rate_first_ask, "follow-up": f.yes_rate_follow_up})
    m = s.groupby("month").agg(calls=("client_id", "count"), yes=("yes", "sum"))
    m["referrals"] = m["yes"] * f.referrals_per_yes
    m["meetings"] = m["referrals"] * f.meeting_rate
    m["new_accounts"] = m["meetings"] * f.close_rate
    m["new_money"] = m["new_accounts"] * f.avg_new_aum
    m["new_money_cum"] = m["new_money"].cumsum()
    return m


def project_by_advisor(schedule: pd.DataFrame, f: Funnel = Funnel()) -> pd.DataFrame:
    s = schedule.copy()
    s["yes"] = s["type"].map({"first ask": f.yes_rate_first_ask, "follow-up": f.yes_rate_follow_up})
    a = s.groupby("advisor").agg(calls=("client_id", "count"), yes=("yes", "sum"))
    a["new_accounts"] = a["yes"] * f.referrals_per_yes * f.meeting_rate * f.close_rate
    a["new_money"] = a["new_accounts"] * f.avg_new_aum
    return a
