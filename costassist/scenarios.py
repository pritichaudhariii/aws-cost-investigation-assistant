"""Synthetic AWS Cost & Usage data with labelled anomalies.

Real CUR exports are private, so the evaluation set is generated: 60 days of
daily line items for several teams/accounts, plus injected anomalies. There
are two tiers:

* ``clean`` (S01-S30): 10 anomaly categories x 3 variants. One step-change
  anomaly per scenario plus *decoy* organic growth in an unrelated service, so
  the analysis has to rank drivers rather than just pick "the thing that went
  up". These are deliberately easy and the pipeline is expected to get them all.
* ``hard`` (H01-H20): 5 kinds x 4 variants that break the assumptions the
  clean tier makes: gradual ramps instead of steps, two concurrent anomalies,
  strong weekday/weekend seasonality in the baseline, an anomaly hidden in
  untagged rows, and a one-day spike that already reverted. See HARD_KINDS.

Both tiers are deterministic for a given seed.

Columns follow a trimmed-down CUR schema:
date, account_id, team, region, service, usage_type, resource_id, usage_amount, cost
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

START = date(2026, 8, 1)
DAYS = 60
END = START + timedelta(days=DAYS - 1)

TEAMS = {
    "payments": "210987654321",
    "search": "320198765432",
    "data-platform": "430219876543",
    "mobile": "540321987654",
}
REGIONS = ["us-east-1", "us-west-2", "eu-west-1"]
REGION_PREFIX = {"us-east-1": "USE1", "us-west-2": "USW2", "eu-west-1": "EU"}

# steady-state spend per team: (service, usage_type template, resource template, daily cost)
BASELINE = [
    ("AmazonEC2", "{p}-BoxUsage:m6i.xlarge", "i-{team}-app{n}", 46.0),
    ("AmazonEC2", "{p}-EBS:VolumeUsage.gp3", "vol-{team}-{n}", 9.0),
    ("AmazonS3", "{p}-TimedStorage-ByteHrs", "{team}-assets", 12.0),
    ("AmazonS3", "{p}-Requests-Tier1", "{team}-assets", 3.0),
    ("AmazonRDS", "{p}-InstanceUsage:db.r6g.large", "db-{team}-main", 38.0),
    ("AWSLambda", "{p}-Lambda-GB-Second", "fn-{team}-worker", 4.0),
    ("AmazonCloudWatch", "{p}-DataProcessing-Bytes", "/aws/{team}/app", 5.0),
    ("AmazonDynamoDB", "{p}-WriteRequestUnits", "tbl-{team}-events", 6.0),
    ("AmazonEC2", "{p}-NatGateway-Bytes", "nat-{team}-a", 7.0),
    ("AWSDataTransfer", "{p}-DataTransfer-Out-Bytes", "{team}-edge", 8.0),
]


@dataclass(frozen=True)
class AnomalyType:
    category: str
    service: str
    usage_type: str  # template with {p}
    resource: str  # template
    daily_cost: float  # extra cost per day once active
    description: str
    question: str  # template


ANOMALIES: list[AnomalyType] = [
    AnomalyType("nat_gateway_data_processing", "AmazonEC2", "{p}-NatGateway-Bytes", "nat-{team}-a", 260.0,
                "Container image pulls and S3 traffic routed through the NAT gateway instead of VPC endpoints",
                "Why did {team}'s networking cost spike {window}?"),
    AnomalyType("idle_ec2_instances", "AmazonEC2", "{p}-BoxUsage:m6i.4xlarge", "i-{team}-loadtest{n}", 180.0,
                "Load-test instances left running after the test finished",
                "What is driving the increase in {team}'s EC2 spend {window}?"),
    AnomalyType("ebs_snapshot_growth", "AmazonEC2", "{p}-EBS:SnapshotUsage", "snap-{team}-nightly", 95.0,
                "Nightly snapshots without a retention policy accumulating",
                "{team} storage costs keep creeping up {window}, what changed?"),
    AnomalyType("s3_request_spike", "AmazonS3", "{p}-Requests-Tier1", "{team}-assets", 210.0,
                "A client retry loop issuing millions of PUT/LIST requests",
                "Why is the S3 bill for {team} so high {window}?"),
    AnomalyType("s3_storage_no_lifecycle", "AmazonS3", "{p}-TimedStorage-ByteHrs", "{team}-raw-logs", 120.0,
                "Raw log bucket growing without lifecycle rules to Glacier or expiry",
                "Investigate the jump in {team}'s S3 storage spend {window}."),
    AnomalyType("cloudwatch_logs_ingestion", "AmazonCloudWatch", "{p}-DataProcessing-Bytes", "/aws/{team}/app", 150.0,
                "Debug-level logging enabled in production",
                "Why did {team}'s CloudWatch charges increase {window}?"),
    AnomalyType("lambda_recursive_loop", "AWSLambda", "{p}-Lambda-GB-Second", "fn-{team}-thumbnailer", 230.0,
                "A Lambda writing back to the bucket that triggers it, causing a recursive loop",
                "{team} Lambda costs exploded {window}, can you find out why?"),
    AnomalyType("rds_overprovisioned", "AmazonRDS", "{p}-InstanceUsage:db.r6g.4xlarge", "db-{team}-reporting", 140.0,
                "A new reporting database sized far above its utilisation",
                "Explain the RDS cost increase for {team} {window}."),
    AnomalyType("dynamodb_on_demand_spike", "AmazonDynamoDB", "{p}-WriteRequestUnits", "tbl-{team}-events", 170.0,
                "A backfill job writing to an on-demand table at full speed",
                "What happened to {team}'s DynamoDB bill {window}?"),
    AnomalyType("cross_region_transfer", "AWSDataTransfer", "{p}-USW2-AWS-Out-Bytes", "{team}-replication", 160.0,
                "Cross-region replication of a high-churn bucket",
                "Why are {team}'s data transfer charges up {window}?"),
]

DECOYS = [
    ("AmazonEC2", "{p}-BoxUsage:m6i.xlarge", "i-{team}-app9", 45.0),  # organic scale-out
    ("AmazonRDS", "{p}-InstanceUsage:db.r6g.large", "db-{team}-replica", 38.0),
]

WINDOWS = [("last week", 7), ("over the last 7 days", 7), ("in the last 10 days", 10)]


@dataclass
class Scenario:
    id: str
    category: str
    team: str
    account_id: str
    region: str
    question: str
    anomaly_start: date
    window_days: int
    service: str
    usage_type: str
    resource_id: str
    description: str
    tier: str = "clean"
    injected_delta_daily: float = 0.0  # mean extra $/day in the window from every injected row (anomaly + decoys)

    @property
    def gold_runbook(self) -> str:
        return self.category


def _rows_for_team(rng, team, account, region, days, weekly_profile=None):
    """Steady-state rows. `weekly_profile` (7 multipliers, Mon..Sun) replaces the mild default
    pattern on the services in SEASONAL_SERVICES; the clean tier never passes one."""
    p = REGION_PREFIX[region]
    rows = []
    for service, ut, res, cost in BASELINE:
        for n in (1, 2) if "BoxUsage" in ut else (1,):
            for d in days:
                weekly = 1.0 + 0.06 * np.sin(2 * np.pi * d.weekday() / 7)
                if weekly_profile is not None and service in SEASONAL_SERVICES:
                    weekly = weekly_profile[d.weekday()]
                c = cost * weekly * rng.normal(1.0, 0.04)
                rows.append((d, account, team, region, service, ut.format(p=p), res.format(team=team, n=n), c * 10, round(c, 4)))
    return rows


def build_scenario(idx: int, seed: int = 7) -> tuple[Scenario, pd.DataFrame]:
    """Scenario `idx` in [0, 30): anomaly type idx % 10, variant idx // 10."""
    rng = np.random.default_rng(seed + idx)
    atype = ANOMALIES[idx % len(ANOMALIES)]
    variant = idx // len(ANOMALIES)
    team_names = list(TEAMS)
    team = team_names[(idx + variant) % len(team_names)]
    region = REGIONS[variant % len(REGIONS)]
    window_label, window_days = WINDOWS[variant]
    days = [START + timedelta(days=i) for i in range(DAYS)]
    start = END - timedelta(days=window_days - 1 - int(rng.integers(0, 3)))

    rows = []
    for t, acct in TEAMS.items():
        rows += _rows_for_team(rng, t, acct, REGIONS[team_names.index(t) % len(REGIONS)] if t != team else region, days)

    p = REGION_PREFIX[region]
    ut = atype.usage_type.format(p=p)
    res = atype.resource.format(team=team, n=1)
    magnitude = atype.daily_cost * (0.8 + 0.4 * variant)
    extra = []  # injected rows, to compute the true delta over the window
    for d in days:
        if d >= start:
            ramp = min(1.0, (d - start).days / 2 + 0.4)
            c = magnitude * ramp * rng.normal(1.0, 0.05)
            extra.append((d, TEAMS[team], team, region, atype.service, ut, res, c * 10, round(c, 4)))

    # decoy: smaller organic growth in a different service, same window
    d_service, d_ut, d_res, d_cost = DECOYS[idx % len(DECOYS)]
    if d_service != atype.service:
        for d in days:
            if d >= start - timedelta(days=3):
                c = d_cost * 0.6 * rng.normal(1.0, 0.05)
                extra.append((d, TEAMS[team], team, region, d_service, d_ut.format(p=p), d_res.format(team=team), c * 10, round(c, 4)))

    df = _frame(rows + extra)
    scenario = Scenario(
        id=f"S{idx + 1:02d}",
        category=atype.category,
        team=team,
        account_id=TEAMS[team],
        region=region,
        question=atype.question.format(team=team, window=window_label),
        anomaly_start=start,
        window_days=window_days,
        service=atype.service,
        usage_type=ut,
        resource_id=res,
        description=atype.description,
        tier="clean",
        injected_delta_daily=_injected_delta(extra, END, window_days),
    )
    return scenario, df


COLUMNS = ["date", "account_id", "team", "region", "service", "usage_type", "resource_id", "usage_amount", "cost"]


def _frame(rows) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    return df


def _injected_delta(extra, end: date, window_days: int) -> float:
    w0 = end - timedelta(days=window_days - 1)
    return round(sum(r[-1] for r in extra if w0 <= r[0] <= end) / window_days, 2)


def _row(d, team, account, region, service, ut, res, c):
    return (d, account, team, region, service, ut, res, c * 10, round(c, 4))


# ----------------------------------------------------------------------------- hard tier

SEASONAL_SERVICES = {"AmazonEC2", "AmazonRDS", "AWSLambda", "AmazonDynamoDB"}
WEEKDAY_HEAVY = [1.0, 1.0, 1.0, 1.0, 1.0, 0.3, 0.3]  # traffic-driven fleet, scaled in at weekends
WEEKEND_HEAVY = [1.0, 1.0, 1.0, 1.0, 1.0, 2.2, 2.2]  # weekend batch processing

HARD_KINDS = ["ramp", "concurrent", "seasonal", "untagged", "reverted_spike"]
_BY_CAT = {a.category: a for a in ANOMALIES}

# which anomaly category each kind/variant injects as the labelled root cause
_HARD_LABELLED = {
    "ramp": ["ebs_snapshot_growth", "s3_storage_no_lifecycle", "cloudwatch_logs_ingestion", "nat_gateway_data_processing"],
    "concurrent": ["nat_gateway_data_processing", "s3_request_spike", "cloudwatch_logs_ingestion", "dynamodb_on_demand_spike"],
    "seasonal": ["cloudwatch_logs_ingestion", "ebs_snapshot_growth", "s3_request_spike", "s3_storage_no_lifecycle"],
    "untagged": ["idle_ec2_instances", "rds_overprovisioned", "s3_storage_no_lifecycle", "lambda_recursive_loop"],
    "reverted_spike": ["nat_gateway_data_processing", "dynamodb_on_demand_spike", "cloudwatch_logs_ingestion", "rds_overprovisioned"],
}
# the second anomaly for "concurrent" (larger % change, smaller $/day) and the one-day spike for "reverted_spike"
_HARD_SECONDARY = {
    "concurrent": ["lambda_recursive_loop", "rds_overprovisioned", "idle_ec2_instances", "cross_region_transfer"],
    "reverted_spike": ["cross_region_transfer", "lambda_recursive_loop", "idle_ec2_instances", "s3_request_spike"],
}
_HARD_QUESTIONS = {
    "ramp": "{team}'s costs have been creeping up {window}, what is behind it?",
    "concurrent": "Why did {team}'s total AWS spend jump {window}? Several things look up.",
    "seasonal": "Why is {team} spending more {window} than usual?",
    "untagged": "{team}'s account bill jumped {window} but nothing tagged to us changed. What is it?",
    "reverted_spike": "Why is {team}'s spend up {window}?",
}


def build_hard_scenario(j: int, seed: int = 7) -> tuple[Scenario, pd.DataFrame]:
    """Hard scenario `j` in [0, 20): kind j % 5 (see HARD_KINDS), variant j // 5.

    Every kind keeps the clean tier's organic decoy and adds its own twist. The
    labelled resource is always the one a FinOps engineer would call the root
    cause: the sustained increase, not the transient or the smaller one.
    """
    rng = np.random.default_rng(seed + 1000 + j)
    kind = HARD_KINDS[j % len(HARD_KINDS)]
    variant = j // len(HARD_KINDS)
    team_names = list(TEAMS)
    team = team_names[(j + variant) % len(team_names)]
    account = TEAMS[team]
    region = REGIONS[(j + 2 * variant) % len(REGIONS)]
    p = REGION_PREFIX[region]
    atype = _BY_CAT[_HARD_LABELLED[kind][variant]]
    window_label, window_days = WINDOWS[variant % len(WINDOWS)]
    end = END
    profile = None

    if kind == "seasonal":
        # a weekday-skewed window over a seasonal footprint: a flat 21-day baseline over-detects
        if variant % 2 == 0:
            profile, end, window_label, window_days = WEEKDAY_HEAVY, _last(END, 4), "in the last 5 days", 5  # Mon-Fri
        else:
            profile, end, window_label, window_days = WEEKEND_HEAVY, _last(END, 6), "in the last 4 days", 4  # Thu-Sun

    days = [START + timedelta(days=i) for i in range((end - START).days + 1)]
    w0 = end - timedelta(days=window_days - 1)
    rows = []
    for t, acct in TEAMS.items():
        rows += _rows_for_team(rng, t, acct, REGIONS[team_names.index(t) % len(REGIONS)] if t != team else region, days,
                               weekly_profile=profile if t == team else None)

    ut = atype.usage_type.format(p=p)
    res = atype.resource.format(team=team, n=1)
    extra = []
    labelled_team, category = team, atype.category

    if kind == "ramp":
        # linear ramp over 5-7 days instead of a step; odd variants start a day before the window (baseline contamination)
        ramp_days = 5 + variant % 3
        start = w0 - timedelta(days=variant % 2)
        magnitude = atype.daily_cost * (0.7 + 0.15 * variant)
        for d in days:
            if d >= start:
                frac = min(1.0, ((d - start).days + 1) / ramp_days)
                extra.append(_row(d, team, account, region, atype.service, ut, res, magnitude * frac * rng.normal(1.0, 0.05)))
        description = f"Gradual {ramp_days}-day ramp of {atype.usage_type.format(p='')[1:]} on {res} instead of a step change"

    elif kind == "concurrent":
        # labelled: the bigger $/day increase on an existing resource. Secondary: a near-idle resource in another
        # service that jumps from cents to tens of dollars (a far larger percentage change, smaller $/day).
        start = w0 + timedelta(days=int(rng.integers(0, 2)))
        magnitude = atype.daily_cost * (0.9 + 0.1 * variant)
        other = _BY_CAT[_HARD_SECONDARY[kind][variant]]
        o_ut, o_res = other.usage_type.format(p=p), other.resource.format(team=team, n=2)
        for d in days:
            if d >= start:
                extra.append(_row(d, team, account, region, atype.service, ut, res, magnitude * rng.normal(1.0, 0.05)))
            tiny = 0.5 * rng.normal(1.0, 0.1)
            bump = 0.35 * magnitude if d >= start else 0.0
            extra.append(_row(d, team, account, region, other.service, o_ut, o_res, tiny + bump * rng.normal(1.0, 0.05)))
        description = (f"Two concurrent increases: {atype.service} {res} (+${magnitude:.0f}/day, labelled) and "
                       f"{other.service} {o_res} (+${0.35 * magnitude:.0f}/day but a ~{0.35 * magnitude / 0.5 * 100:.0f}% jump)")

    elif kind == "seasonal":
        # modest sustained anomaly in a non-seasonal service while the team's compute has a strong weekly pattern
        start = w0
        magnitude = atype.daily_cost * 0.35
        for d in days:
            if d >= start:
                extra.append(_row(d, team, account, region, atype.service, ut, res, magnitude * rng.normal(1.0, 0.05)))
        shape = "weekday-heavy, scaled in at weekends" if variant % 2 == 0 else "weekend batch-heavy"
        description = (f"Team compute is {shape}; window is {window_label[7:]} ending {end.strftime('%A')}, "
                       f"real anomaly is a modest +${magnitude:.0f}/day on {res}")

    elif kind == "untagged":
        # the new resource was created without a team tag: it is billed to the team's account but team is empty
        start = w0 + timedelta(days=int(rng.integers(0, 2)))
        magnitude = atype.daily_cost * (0.8 + 0.1 * variant)
        res = atype.resource.format(team=f"acct{account[-4:]}", n=1)
        for d in days:
            if d >= start:
                extra.append(_row(d, None, account, region, atype.service, ut, res, magnitude * rng.normal(1.0, 0.05)))
        category = "cost_allocation_tags"
        description = f"New {atype.service} resource {res} in {team}'s account with no team tag (+${magnitude:.0f}/day untagged)"

    else:  # reverted_spike
        # sustained moderate anomaly plus a one-day spike in another service, large enough to dominate a window mean
        start = w0 + timedelta(days=int(rng.integers(0, 2)))
        magnitude = atype.daily_cost * 0.45
        other = _BY_CAT[_HARD_SECONDARY[kind][variant]]
        o_ut, o_res = other.usage_type.format(p=p), other.resource.format(team=team, n=3)
        spike_day = w0 + timedelta(days=1 + int(rng.integers(0, 3)))
        spike = 1.6 * window_days * magnitude
        for d in days:
            if d >= start:
                extra.append(_row(d, team, account, region, atype.service, ut, res, magnitude * rng.normal(1.0, 0.05)))
        extra.append(_row(spike_day, team, account, region, other.service, o_ut, o_res, spike * rng.normal(1.0, 0.05)))
        description = (f"Sustained +${magnitude:.0f}/day on {res}; decoy one-day ${spike:.0f} spike on {other.service} "
                       f"{o_res} ({spike_day}) that already reverted")

    d_service, d_ut, d_res, d_cost = DECOYS[j % len(DECOYS)]
    if d_service != atype.service:
        for d in days:
            if d >= w0 - timedelta(days=3):
                extra.append(_row(d, team, account, region, d_service, d_ut.format(p=p), d_res.format(team=team),
                                  d_cost * 0.6 * rng.normal(1.0, 0.05)))

    scenario = Scenario(
        id=f"H{j + 1:02d}",
        category=category,
        team=labelled_team,
        account_id=account,
        region=region,
        question=_HARD_QUESTIONS[kind].format(team=team, window=window_label),
        anomaly_start=start,
        window_days=window_days,
        service=atype.service,
        usage_type=ut,
        resource_id=res,
        description=description,
        tier="hard",
        injected_delta_daily=_injected_delta(extra, end, window_days),
    )
    return scenario, _frame(rows + extra)


def _last(end: date, weekday: int) -> date:
    """Most recent `weekday` (Mon=0) on or before `end`."""
    return end - timedelta(days=(end.weekday() - weekday) % 7)


N_CLEAN = len(ANOMALIES) * 3
N_HARD = len(HARD_KINDS) * 4
TIERS = ("clean", "hard")


def all_scenarios(seed: int = 7, tier: str | None = None) -> list[tuple[Scenario, pd.DataFrame]]:
    """All 50 scenarios (clean first), or one tier."""
    out = []
    if tier in (None, "clean"):
        out += [build_scenario(i, seed) for i in range(N_CLEAN)]
    if tier in (None, "hard"):
        out += [build_hard_scenario(j, seed) for j in range(N_HARD)]
    return out


def scenario_by_id(sid: str, seed: int = 7) -> tuple[Scenario, pd.DataFrame]:
    """'S07' -> clean scenario 7, 'H03' -> hard scenario 3."""
    sid = sid.upper()
    n = int(sid[1:]) - 1
    if sid.startswith("H"):
        return build_hard_scenario(n, seed)
    return build_scenario(n, seed)
