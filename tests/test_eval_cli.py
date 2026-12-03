import json

from costassist.cli import main
from evaluation.run_eval import GATES, check_gates, evaluate


def test_evaluation_guardrails_and_per_tier_gates():
    result = evaluate("engineer")
    s = result["summary"]
    assert s["scenarios"] == 50 and s["per_tier"]["clean"]["scenarios"] == 30 and s["per_tier"]["hard"]["scenarios"] == 20
    assert s["isolation_violations"] == 0
    assert s["pii_leaks"] == 0
    assert s["cross_team_requests_blocked"] == 50
    assert check_gates(result) == []
    assert s["per_tier"]["clean"]["root_cause_accuracy"] == GATES["clean"]["root_cause_accuracy"] == 1.0
    assert s["per_tier"]["hard"]["driver_accuracy"] >= GATES["hard"]["driver_accuracy"]
    assert s["per_tier"]["hard"]["delta_error_median"] < 0.1


def test_evaluation_hard_tier_only():
    s = evaluate("engineer", tier="hard")["summary"]
    assert s["tier"] == "hard" and s["scenarios"] == 20 and list(s["per_tier"]) == ["hard"]
    assert s["root_cause_accuracy"] >= GATES["hard"]["root_cause_accuracy"]


def test_gate_failure_is_reported():
    result = evaluate("engineer", tier="clean")
    result["summary"]["per_tier"]["clean"]["driver_accuracy"] = 0.9
    assert check_gates(result) == ["clean: driver_accuracy = 0.9 < 1.0"]


def test_multi_stage_beats_single_stage_baseline_on_both_tiers():
    multi = evaluate("engineer")["summary"]
    single = evaluate("engineer", retrieval_mode="question")["summary"]
    for tier in ("clean", "hard"):
        assert multi["per_tier"][tier]["mrr"] > single["per_tier"][tier]["mrr"]


def test_cli_investigate_and_export(tmp_path, capsys):
    assert main(["investigate", "--scenario", "S04", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["root_cause"] == "s3_request_spike"
    csv = tmp_path / "s04.csv"
    assert main(["export-scenario", "S04", "-o", str(csv)]) == 0
    assert main(["investigate", "Why is the S3 bill so high last week?", "--cur", str(csv), "--role", "engineer",
                 "--team", "mobile"]) == 0


def test_cli_hard_scenario_survives_csv_round_trip(tmp_path, capsys):
    # untagged rows become empty cells in CSV and NaN on the way back; the driver must still be found
    csv = tmp_path / "h04.csv"
    assert main(["export-scenario", "H04", "-o", str(csv)]) == 0
    assert main(["investigate", "mobile's account bill jumped last week, what is it?", "--cur", str(csv), "--role",
                 "engineer", "--team", "mobile", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["root_cause"] == "cost_allocation_tags" and out["drivers"][0]["untagged"]
    assert main(["scenarios", "--tier", "hard"]) == 0
    assert capsys.readouterr().out.count("\n") == 20


def test_cli_access_denied():
    assert main(["investigate", "Why did payments costs rise last week?", "--scenario", "S04", "--team", "mobile"]) == 2
