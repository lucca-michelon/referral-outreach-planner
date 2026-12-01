"""Client books: load a real one from CSV or generate a synthetic one.

A book has one row per client: advisor, client_id, aum (assets under
management, in R$). Extra columns are kept and carried to the schedule.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED = ["advisor", "client_id", "aum"]


def load_book(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Book is missing columns: {missing}")
    df["aum"] = pd.to_numeric(df["aum"], errors="coerce")
    df = df.dropna(subset=["aum"])
    return df[df["aum"] > 0].reset_index(drop=True)


def synthetic_book(n_advisors: int = 4, seed: int = 7) -> pd.DataFrame:
    """Fake book with the heavy-tailed AUM typical of wealth management.

    Client AUM follows a lognormal distribution (median ~R$ 250k), so a small
    share of clients holds most of the assets, as in real advisory books.
    """
    rng = np.random.default_rng(seed)
    first = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Felipe", "Gabi", "Hugo"]
    rows = []
    for a in range(n_advisors):
        advisor = f"{first[a % len(first)]} (Advisor {a + 1})"
        n_clients = int(rng.integers(120, 260))
        aum = rng.lognormal(mean=np.log(250_000), sigma=1.35, size=n_clients)
        tenure = rng.integers(1, 15, size=n_clients)
        for i in range(n_clients):
            rows.append({
                "advisor": advisor,
                "client_id": f"A{a + 1}-C{i + 1:03d}",
                "aum": round(float(aum[i]), 2),
                "years_as_client": int(tenure[i]),
            })
    return pd.DataFrame(rows)
