from datetime import date

from costassist.analysis import analyze
from costassist.query import plan


def test_query_plan_window_and_team():
    p = plan("Why did payments' S3 bill go up in the last 10 days?", date(2026, 9, 29), ["payments", "search"])
    assert p.team == "payments"
    assert p.service_hint == "AmazonS3"
    assert p.window_days == 10 and p.window_end == date(2026, 9, 29)
    assert plan("what happened last week", date(2026, 9, 29), []).window_days == 7
    assert plan("what happened yesterday", date(2026, 9, 29), []).window_days == 1


def test_top_driver_is_the_injected_anomaly_not_the_decoy(scenario_nat):
    sc, df = scenario_nat
    p = plan(sc.question, df["date"].max().date(), list(df["team"].unique()))
    a = analyze(df, p)
    assert a.top.resource_id == sc.resource_id
    assert a.total_delta_daily > 0
    assert a.drivers[0].delta_daily >= a.drivers[-1].delta_daily or a.drivers[0].zscore > a.drivers[-1].zscore


def test_analysis_is_scoped_to_team(scenario_nat):
    sc, df = scenario_nat
    p = plan("why did mobile spend change last week", df["date"].max().date(), list(df["team"].unique()))
    a = analyze(df, p)
    assert all("mobile" in d.resource_id for d in a.drivers)


def _plan_for(sc, df):
    return plan(sc.question, df["date"].max().date(), sorted(t for t in df["team"].dropna().unique()))


def test_seasonal_baseline_is_matched_by_weekday():
    # H03: weekday-heavy compute, Mon-Fri window. A flat baseline over-reports the increase on every seasonal resource.
    from costassist import analysis as mod
    from costassist.scenarios import scenario_by_id

    sc, df = scenario_by_id("H03")
    p = _plan_for(sc, df)
    a = analyze(df, p)
    assert a.seasonal_baseline
    assert a.top.resource_id == sc.resource_id
    assert abs(a.total_delta_daily - sc.injected_delta_daily) / sc.injected_delta_daily < 0.1
    # same data with the seasonal path switched off: the reported total is inflated by the weekday mix
    old = mod.SEASONALITY_THRESHOLD
    mod.SEASONALITY_THRESHOLD = 10.0
    try:
        naive = analyze(df, p)
    finally:
        mod.SEASONALITY_THRESHOLD = old
    assert not naive.seasonal_baseline
    assert naive.total_delta_daily > 1.25 * sc.injected_delta_daily
    assert len([d for d in naive.drivers if d.service == "AmazonEC2" and "app" in d.resource_id]) >= 1


def test_reverted_one_day_spike_is_not_the_top_driver():
    from costassist.scenarios import scenario_by_id

    sc, df = scenario_by_id("H05")
    a = analyze(df, _plan_for(sc, df))
    assert a.top.resource_id == sc.resource_id and not a.top.transient
    spike = next(d for d in a.drivers if d.resource_id != sc.resource_id and d.transient)
    # the spike's mean increase is larger than the real anomaly's, but almost none of it is sustained
    assert spike.delta_daily > a.top.delta_daily
    assert spike.sustained_delta_daily < 0.1 * spike.delta_daily
    assert "already reverted" not in a.top.resource_id


def test_untagged_rows_become_their_own_driver(chunks):
    from costassist.pipeline import CostInvestigator, Requester
    from costassist.scenarios import scenario_by_id

    sc, df = scenario_by_id("H04")
    p = _plan_for(sc, df)
    a = analyze(df, p)
    assert a.top.resource_id == sc.resource_id and a.top.untagged and a.top.new_resource
    assert not any(d.untagged for d in a.drivers[1:])
    # end to end: the tagging runbook is the root cause and the answer says why
    r = CostInvestigator(df, chunks=chunks, llm=None).investigate(sc.question, Requester("engineer", sc.team))
    assert r.root_cause == "cost_allocation_tags"
    assert "no `team` tag" in r.answer
    assert r.actions and all("[cost_allocation_tags]" in x for x in r.actions)
    # another team's engineer still cannot see it through the untagged path
    other = analyze(df, plan("why did search spend change last week", df["date"].max().date(), ["search"]))
    assert all(not d.untagged for d in other.drivers)
