"""Stage 2 - structured cost analysis over Cost & Usage data.

Compares cost in the question window with a trailing baseline and ranks
drivers at the (service, usage type, resource, region) level. A driver's score
is sustained $/day x log1p(z), where z compares the increase with the
resource's own baseline variability, so a large organic increase in a noisy
service ranks below a sudden step change of similar size.

Three details come from the "hard" evaluation tier, which breaks the clean
step-change assumption:

* Seasonality. When the scoped baseline has a weekly pattern (the busiest and
  quietest weekday means differ by more than SEASONALITY_THRESHOLD of the daily
  mean), each window day is compared with the same weekday in the baseline
  instead of the flat baseline mean, and z uses the residual after removing
  that pattern. Otherwise a Mon-Fri window over a fleet that scales in at
  weekends looks like a 20-30% increase on every resource.
* Sustained vs transient. Drivers are ranked by the *median* daily increase
  over the window (`sustained_delta_daily`), not the mean. A one-day spike that
  already reverted inflates the mean but not the median, so it drops below a
  smaller increase that is still happening. The mean stays in `delta_daily`
  because it is what the bill shows, and `transient` marks drivers where most
  of the mean increase was not sustained.
* Untagged cost. Rows with no `team` tag cannot be scoped by team. `scope`
  attributes them to the team(s) owning the account they were billed to and
  `analyze` keeps them apart (`untagged=True`), so a new untagged resource
  surfaces as its own driver and retrieval can map it to the tagging runbook.
  In a shared account this attribution would need a stricter owner rule.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import timedelta

import numpy as np
import pandas as pd

from .query import QueryPlan

SEASONALITY_THRESHOLD = 0.25
KEYS = ["service", "usage_type", "resource_id", "region"]


@dataclass
class Driver:
    service: str
    usage_type: str
    resource_id: str
    region: str
    baseline_daily: float
    window_daily: float
    delta_daily: float
    zscore: float
    first_seen: str
    new_resource: bool
    sustained_delta_daily: float = 0.0
    untagged: bool = False

    @property
    def pct_change(self) -> float:
        return float("inf") if self.baseline_daily == 0 else 100 * self.delta_daily / self.baseline_daily

    @property
    def transient(self) -> bool:
        """Less than half of the mean increase is still there on a typical window day."""
        return self.delta_daily > 0 and self.sustained_delta_daily < 0.5 * self.delta_daily

    def to_dict(self) -> dict:
        d = asdict(self)
        d["pct_change"] = None if self.baseline_daily == 0 else round(self.pct_change, 1)
        d["transient"] = self.transient
        return d


@dataclass
class CostAnalysis:
    total_baseline_daily: float
    total_window_daily: float
    by_service: list[dict]
    drivers: list[Driver]
    seasonal_baseline: bool = False

    @property
    def total_delta_daily(self) -> float:
        return self.total_window_daily - self.total_baseline_daily

    @property
    def top(self) -> Driver | None:
        return self.drivers[0] if self.drivers else None


def untagged_mask(df: pd.DataFrame) -> pd.Series:
    """Rows whose team tag is missing (NaN, or empty after a CSV round trip)."""
    team = df["team"]
    return team.isna() | (team.astype(str).str.strip() == "")


def scope(df: pd.DataFrame, plan: QueryPlan) -> pd.DataFrame:
    """Rows for the plan's team, plus untagged rows billed to an account that team's tagged rows live in."""
    if not plan.team:
        return df
    mine = df["team"] == plan.team
    accounts = df.loc[mine, "account_id"].unique()
    return df[mine | (untagged_mask(df) & df["account_id"].isin(accounts))]


def weekly_pattern_strength(total_daily: pd.Series) -> float:
    """Spread of the per-weekday medians as a fraction of the overall daily mean (0 = flat week).

    Medians, so a single anomalous day in the baseline does not look like a weekly pattern."""
    if len(total_daily) < 14 or total_daily.mean() <= 0:
        return 0.0
    by_weekday = total_daily.groupby(total_daily.index.day_of_week).median()
    return float((by_weekday.max() - by_weekday.min()) / total_daily.mean())


def analyze(df: pd.DataFrame, plan: QueryPlan, top_n: int = 5) -> CostAnalysis:
    df = scope(df, plan)
    df = df.assign(untagged=untagged_mask(df))
    df[KEYS] = df[KEYS].fillna("")
    w0, w1 = pd.Timestamp(plan.window_start), pd.Timestamp(plan.window_end)
    b1 = w0 - timedelta(days=1)
    b0 = w0 - timedelta(days=plan.baseline_days)
    base_days, win_days = pd.date_range(b0, b1), pd.date_range(w0, w1)
    keys = KEYS + ["untagged"]

    span = df[(df["date"] >= b0) & (df["date"] <= w1)]
    daily = (span.groupby(keys + ["date"])["cost"].sum().unstack("date")
             .reindex(columns=pd.date_range(b0, w1), fill_value=0.0).fillna(0.0))
    base_m, win_m = daily[base_days], daily[win_days]

    seasonal = weekly_pattern_strength(base_m.sum(axis=0)) > SEASONALITY_THRESHOLD
    if seasonal:
        # expected cost per key for each weekday, then the expectation for the actual days in the window
        by_wd = base_m.T.groupby(base_days.day_of_week).mean().T.reindex(columns=range(7))
        by_wd = by_wd.apply(lambda row: row.fillna(row.mean()), axis=1)
        expected_daily = by_wd.loc[:, win_days.day_of_week].to_numpy()
        std = (base_m.to_numpy() - by_wd.loc[:, base_days.day_of_week].to_numpy()).std(axis=1)
    else:
        expected_daily = np.repeat(base_m.mean(axis=1).to_numpy()[:, None], len(win_days), axis=1)
        std = base_m.std(axis=1).to_numpy()

    res = pd.DataFrame(index=daily.index)
    res["baseline"] = expected_daily.mean(axis=1)
    res["window"] = win_m.mean(axis=1)
    res["delta"] = res["window"] - res["baseline"]
    res["sustained"] = np.median(win_m.to_numpy() - expected_daily, axis=1)
    res["z"] = res["sustained"] / np.maximum(std, 0.05 * np.maximum(res["baseline"], 1.0))
    # rank: sustained dollars first, damped by how unusual the change is; the mean breaks ties (reverted spikes end up last)
    res["score"] = res["sustained"].clip(lower=0) * np.log1p(res["z"].clip(lower=0))

    svc = res.groupby(level="service")[["baseline", "window", "delta"]].sum()
    by_service = [
        {"service": s, "baseline_daily": round(r.baseline, 2), "window_daily": round(r.window, 2), "delta_daily": round(r.delta, 2)}
        for s, r in svc.sort_values("delta", ascending=False).iterrows()
    ]
    first_seen = df.groupby(keys)["date"].min()

    drivers = []
    ranked = res[res["delta"] > 0].sort_values(["score", "delta"], ascending=False).head(top_n)
    for idx, r in ranked.iterrows():
        fs = first_seen.get(idx)
        drivers.append(Driver(
            service=idx[0], usage_type=idx[1], resource_id=idx[2], region=idx[3],
            baseline_daily=round(float(r.baseline), 2), window_daily=round(float(r.window), 2),
            delta_daily=round(float(r.delta), 2), zscore=round(float(r.z), 1),
            first_seen=str(fs.date()) if fs is not None else "",
            new_resource=bool(fs is not None and fs >= b0 and r.baseline == 0),
            sustained_delta_daily=round(float(r.sustained), 2), untagged=bool(idx[4]),
        ))
    return CostAnalysis(
        total_baseline_daily=round(float(res["baseline"].sum()), 2),
        total_window_daily=round(float(res["window"].sum()), 2),
        by_service=by_service,
        drivers=drivers,
        seasonal_baseline=bool(seasonal),
    )
