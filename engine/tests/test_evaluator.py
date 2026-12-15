from audit.evaluator import evaluate


OS = {"type": "course", "code": "CSCI-UA 202"}
ELECTIVE = {"type": "pattern", "pattern": "CSCI-UA 4**"}


def test_depth_first_order_and_progress():
    rules = {"type": "all_of", "label": "Major", "children": [
        {"type": "all_of", "children": [OS]},
        {"type": "n_of", "n": 2, "label": "Electives", "children": [ELECTIVE]},
        {"type": "credits_from", "credits": 4, "label": "Math",
         "children": [{"type": "pattern", "pattern": "MATH-UA ***"}]},
    ]}
    rows = evaluate(rules, ["CSCI-UA 202", "CSCI-UA 480", "CSCI-UA 480"], {})
    assert [(r["label"], r["status"], r["have"], r["needed"]) for r in rows] == [
        ("Major", "partial", 1, 3),
        ("Electives", "partial", 1, 2),
        ("Math", "unmet", 0, 4),
    ]
    assert rows[0]["satisfied_by"] == ["CSCI-UA 202", "CSCI-UA 480"]
    assert rows[2]["satisfied_by"] == []


def test_one_pattern_can_satisfy_multiple_slots_without_duplicates():
    rules = {"type": "n_of", "n": 2, "label": "Electives", "children": [
        ELECTIVE, {"type": "course", "code": "CSCI-UA 480"},
    ]}
    row, = evaluate(rules, ["CSCI-UA 480", "CSCI-UA 479", "CSCI-UA 48",
                            "CSCI-UA 4800", "CSCI-UA 380"], {})
    assert row["status"] == "met"
    assert row["have"] == 2
    assert row["satisfied_by"] == ["CSCI-UA 479", "CSCI-UA 480"]


def test_credit_rule_counts_each_course_once_and_uses_catalog_values():
    rules = {"type": "credits_from", "credits": 6, "label": "CS", "children": [
        OS, {"type": "pattern", "pattern": "CSCI-UA ***"},
    ]}
    selected = ["CSCI-UA 202", "CSCI-UA 202", "CSCI-UA 101"]
    row, = evaluate(rules, selected, {"CSCI-UA 202": 4})
    assert row["status"] == "partial"
    assert row["have"] == 4
    row, = evaluate(rules, selected, {"CSCI-UA 202": 4, "CSCI-UA 101": 2})
    assert row["status"] == "met"
    assert row["have"] == 6


def test_group_counts_as_one_satisfied_child_and_leaves_are_hidden():
    rules = {"type": "n_of", "label": "Choose one", "n": 1, "children": [
        {"type": "all_of", "children": [OS, ELECTIVE]},
    ]}
    assert evaluate(rules, ["CSCI-UA 202"], {})[0]["have"] == 0
    assert evaluate(rules, ["CSCI-UA 202", "CSCI-UA 480"], {})[0]["have"] == 1
    assert evaluate(OS, ["CSCI-UA 202"], {}) == []
