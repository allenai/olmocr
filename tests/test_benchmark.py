from olmocr.bench.benchmark import build_json_report_entry


def test_build_json_report_entry_holds_the_printed_summary() -> None:
    entry = build_json_report_entry(
        candidate_name="candidate_a",
        average_score=0.75,
        total_tests=4,
        errors=[],
        test_type_breakdown={"table": [1.0, 0.0], "text": [1.0]},
        confidence_interval=(0.6, 0.9),
        confidence_level=0.95,
        jsonl_results={
            "a.jsonl": {"total": 2, "passed": 1, "scores": [1.0, 0.0]},
            "b.jsonl": {"total": 0, "passed": 0, "scores": []},
        },
    )

    assert entry["candidate"] == "candidate_a"
    assert entry["average_score"] == 0.75
    assert entry["total_tests"] == 4
    assert entry["errors"] == []
    assert entry["confidence_interval"] == {"low": 0.6, "high": 0.9, "level": 0.95}
    assert entry["test_types"] == {
        "table": {"average_pass_rate": 0.5, "num_tests": 2},
        "text": {"average_pass_rate": 1.0, "num_tests": 1},
    }
    # An empty JSONL group is left out, as it prints nothing.
    assert entry["jsonl_files"] == {
        "a.jsonl": {"passed": 1, "total": 2, "pass_rate": 0.5}
    }
