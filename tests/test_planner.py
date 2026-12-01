import pandas as pd
import pytest

from outreach_planner.data import load_book, synthetic_book
from outreach_planner.funnel import Funnel, project
from outreach_planner.pareto import pareto_clients
from outreach_planner.report import write
from outreach_planner.schedule import build_schedule, monthly_load


@pytest.fixture(scope="module")
def book():
    return synthetic_book(n_advisors=3, seed=1)


@pytest.fixture(scope="module")
def pareto(book):
    return pareto_clients(book, 0.80)


def test_pareto_covers_threshold_minimally(book, pareto):
    for adv, sel in pareto.groupby("advisor"):
        total = book.loc[book["advisor"] == adv, "aum"].sum()
        covered = sel["aum"].sum() / total
        assert covered >= 0.80
        # dropping the smallest selected client must fall below the threshold
        assert (sel["aum"].sum() - sel["aum"].min()) / total < 0.80


def test_selected_are_the_largest(book, pareto):
    for adv, sel in pareto.groupby("advisor"):
        others = book[(book["advisor"] == adv) & ~book["client_id"].isin(sel["client_id"])]
        assert sel["aum"].min() >= others["aum"].max()


def test_smallest_first_largest_last(pareto):
    for _, g in pareto.groupby("advisor"):
        g = g.sort_values("contact_order")
        assert g["aum"].is_monotonic_increasing
        assert g.iloc[-1]["aum_rank"] == 1


def test_schedule_rules(pareto):
    s = build_schedule(pareto, "2027-01", months=12, follow_up_every=3)
    first = s[s["touch"] == 1]
    # every selected client gets exactly one first ask within the year
    assert set(first["client_id"]) == set(pareto["client_id"])
    assert first["client_id"].is_unique
    # follow-ups exactly every 3 months
    for _, g in s.groupby("client_id"):
        months = pd.PeriodIndex(g["month"], freq="M").sort_values()
        assert all((b - a).n == 3 for a, b in zip(months[:-1], months[1:]))
    # first asks are evenly spread: no month has more than ceil(n/12) per advisor
    for adv, g in first.groupby("advisor"):
        n = (pareto["advisor"] == adv).sum()
        assert g.groupby("month").size().max() <= -(-n // 12)


def test_funnel_math(pareto):
    s = build_schedule(pareto)
    f = Funnel(yes_rate_first_ask=0.2, yes_rate_follow_up=0.1, referrals_per_yes=2,
               meeting_rate=0.5, close_rate=0.5, avg_new_aum=100_000)
    p = project(s, f)
    n_first = (s["type"] == "first ask").sum()
    n_follow = (s["type"] == "follow-up").sum()
    expected_accounts = (n_first * 0.2 + n_follow * 0.1) * 2 * 0.5 * 0.5
    assert p["new_accounts"].sum() == pytest.approx(expected_accounts)
    assert p["new_money_cum"].iloc[-1] == pytest.approx(expected_accounts * 100_000)


def test_load_book_validation(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("advisor,aum\nX,10\n")
    with pytest.raises(ValueError):
        load_book(bad)
    ok = tmp_path / "ok.csv"
    ok.write_text("advisor,client_id,aum\nX,1,100\nX,2,abc\nX,3,0\n")
    assert len(load_book(ok)) == 1


def test_report(book, pareto, tmp_path):
    from outreach_planner.funnel import project_by_advisor
    from outreach_planner.pareto import pareto_summary
    s = build_schedule(pareto)
    f = Funnel()
    path = write(tmp_path, book, pareto, pareto_summary(book, pareto), s, project(s, f),
                 project_by_advisor(s, f), f, 0.80)
    md = path.read_text()
    assert "Referral outreach plan" in md and "nan" not in md
    assert len(list(tmp_path.glob("*.svg"))) == 3
    assert monthly_load(s).values.sum() == len(s)
