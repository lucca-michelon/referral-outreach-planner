# Referral Outreach Planner

Turns a financial advisor's client book into a 12-month referral plan: **who to ask, in what order, and when**. It also projects how much new money the plan should bring in.

```bash
python -m outreach_planner --book examples/sample_book.csv --start 2027-01
```

➡️ **[See the output for a sample team](examples/output/summary.md)** (synthetic data: 4 advisors, 817 clients)

---

## Impact

I designed this routine for the B2B channel of a wealth management firm, which serves a network of ~180 independent investment advisory offices. I worked directly with the 30 largest offices.

In 2026, **the offices that adopted the routine raised 30% more new money than the rest of the network**. The planner worked together with training sessions I ran on how to ask clients for referrals.

The original was built in Power BI on the firm's data. This repository rebuilds the same logic in Python, on a synthetic client book, so the rules are readable in code.

## The problem

Referrals are the cheapest source of new clients for an advisor, but most advisors only ask when the moment happens to come up. Without a routine, the clients most likely to refer are asked too rarely or never, and the advisor has no way to know whether the effort is paying off.

## The rules

**1. Ask the clients that hold 80% of the book.** Larger clients usually have the closest relationship with their advisor, so they are the most likely to refer friends and family. In the sample book that is about a third of the clients ([pareto.py](outreach_planner/pareto.py)).

**2. Start with the smallest and finish with the largest.** Inside that group, the advisor practices the referral conversation with lower-stakes clients first and reaches the top of the book already confident. The largest client gets the first ask in the last month.

**3. Everyone once a year, then every 3 months.** First asks are spread evenly over 12 months. After the first ask, each client is approached again every quarter ([schedule.py](outreach_planner/schedule.py)).

**4. Measure it as a funnel.** Asks → referrals → meetings → new accounts → new money. The calculator turns the plan into an expected result and shows which stage to work on ([funnel.py](outreach_planner/funnel.py)).

![pareto](examples/output/pareto.svg)

## Output

| File | What it is |
|---|---|
| `schedule.csv` | One row per ask: advisor, month, week, client, AUM, first ask or follow-up. This is what each advisor works from. |
| `summary.md` | Coverage per advisor, the first weeks of the plan, monthly load and the projected result. |
| `*.svg` | Pareto curves, asks per month, projected new money. |

![load](examples/output/monthly_load.svg)

Year one ramps up as follow-ups accumulate. From the last quarter on, the plan runs at a steady pace of about 22 asks per advisor per month, roughly one per working day.

## Run it

```bash
pip install -r requirements.txt

python -m outreach_planner                               # synthetic book
python -m outreach_planner --book my_clients.csv        # your own book: advisor, client_id, aum
python -m outreach_planner --threshold 0.7 --follow-up 2 # different rules

python -m pytest -q
```

Funnel rates are placeholders in [`funnel.py`](outreach_planner/funnel.py). Calibrate them with your office's own conversion history.

## Other tools I built in the same role

These ran on internal data, so they are described here without code.

- **Monthly results reports:** Python consolidates the controllership databases of all offices and calculates the financial indicators. Excel macros then produce the reports per office and per advisor. Closing went from **15 days to a few hours**, and the reports are ready on the 5th business day.
- **Target-setting tool:** projects each office's and each advisor's target for the next year using 6 methods on historical results, and suggests the average as the target.
- **Project tracker:** connects Microsoft Planner to Power BI through Power Automate. Leadership gets live visibility of the consulting team's projects, timelines and the reasons for delays.

## Stack

Python · pandas · matplotlib · pytest (originally Power BI)
