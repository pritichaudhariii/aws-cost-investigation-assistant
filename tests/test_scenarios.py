import pandas as pd

from costassist.analysis import untagged_mask
from costassist.scenarios import (
    HARD_KINDS,
    N_CLEAN,
    N_HARD,
    all_scenarios,
    build_hard_scenario,
    build_scenario,
    scenario_by_id,
)


def test_tiers_counts_and_ids():
    scenarios = all_scenarios()
    assert len(scenarios) == N_CLEAN + N_HARD == 50
    assert [sc.tier for sc, _ in scenarios] == ["clean"] * 30 + ["hard"] * 20
    ids = [sc.id for sc, _ in scenarios]
    assert len(set(ids)) == 50 and ids[0] == "S01" and ids[-1] == "H20"
    assert [sc.id for sc, _ in all_scenarios(tier="hard")] == [f"H{i:02d}" for i in range(1, 21)]
    assert scenario_by_id("h03")[0].id == "H03" and scenario_by_id("S07")[0].id == "S07"


def test_hard_scenarios_are_deterministic_and_valid():
    for j in range(N_HARD):
        (a, df_a), (b, df_b) = build_hard_scenario(j), build_hard_scenario(j)
        assert a == b and df_a.equals(df_b)
        assert a.tier == "hard" and a.description and "\n" not in a.description
        assert a.team.lower() in a.question.lower()
        assert a.injected_delta_daily > 0
        assert set(df_a.columns) == set(build_scenario(0)[1].columns)
        assert df_a["cost"].ge(0).all() and pd.api.types.is_datetime64_any_dtype(df_a["date"])
        # the labelled resource exists in the data with the labelled service / usage type
        hit = df_a[(df_a["resource_id"] == a.resource_id) & (df_a["service"] == a.service) & (df_a["usage_type"] == a.usage_type)]
        assert len(hit) > 0
    # a different seed changes the data but not the labels
    sc2, df2 = build_hard_scenario(3, seed=11)
    assert sc2.id == build_hard_scenario(3)[0].id and not df2.equals(build_hard_scenario(3)[1])


def test_clean_tier_unchanged_by_hard_tier_additions():
    sc, df = build_scenario(0)
    assert sc.tier == "clean" and sc.id == "S01" and sc.injected_delta_daily > 0
    assert untagged_mask(df).sum() == 0


def test_each_hard_kind_has_its_twist():
    by_kind = {k: [build_hard_scenario(j) for j in range(N_HARD) if HARD_KINDS[j % 5] == k] for k in HARD_KINDS}
    for sc, df in by_kind["untagged"]:
        rows = df[df["resource_id"] == sc.resource_id]
        assert untagged_mask(rows).all() and (rows["account_id"] == sc.account_id).all()
        assert sc.category == sc.gold_runbook == "cost_allocation_tags"
    for sc, df in by_kind["reverted_spike"]:
        end = df["date"].max()
        win = df[df["date"] > end - pd.Timedelta(days=sc.window_days)]
        spikes = win[win["cost"] > 3 * sc.injected_delta_daily]
        assert len(spikes) == 1 and spikes.iloc[0]["resource_id"] != sc.resource_id
    for sc, df in by_kind["seasonal"]:
        team = df[(df["team"] == sc.team) & (df["service"] == "AmazonEC2")]
        daily = team.groupby("date")["cost"].sum()
        weekend, weekday = daily[daily.index.day_of_week >= 5].mean(), daily[daily.index.day_of_week < 5].mean()
        assert abs(weekend - weekday) / weekday > 0.4
    for sc, df in by_kind["ramp"]:
        anomaly = df[df["resource_id"] == sc.resource_id].sort_values("date")["cost"].to_numpy()
        assert anomaly[0] < 0.5 * anomaly[-1]  # grew gradually
    for sc, _df in by_kind["concurrent"]:
        assert "Two concurrent" in sc.description
