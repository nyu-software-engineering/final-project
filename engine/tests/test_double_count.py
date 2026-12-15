from audit.evaluator import evaluate


def test_flags_both_branches_but_not_their_parent():
    course = {"type": "course", "code": "IMNY-UT 291"}
    rules = {"type": "all_of", "label": "Major", "children": [
        {"type": "n_of", "n": 1, "label": "Media Arts", "children": [course]},
        {"type": "all_of", "children": [
            {"type": "n_of", "n": 1, "label": "Research", "children": [course]},
        ]},
        {"type": "all_of", "label": "Other",
         "children": [{"type": "course", "code": "IMNY-UT 102"}]},
    ]}
    rows = evaluate(rules, ["IMNY-UT 291", "IMNY-UT 102"], {})
    assert [r["may_double_count"] for r in rows] == [False, True, True, False]


def test_ancestors_and_repeated_input_never_trigger_the_warning():
    rules = {"type": "all_of", "label": "Major", "children": [
        {"type": "all_of", "label": "Core", "children": [
            {"type": "all_of", "label": "Systems",
             "children": [{"type": "course", "code": "CSCI-UA 202"}]},
        ]},
    ]}
    rows = evaluate(rules, ["CSCI-UA 202", "CSCI-UA 202"], {})
    assert [r["may_double_count"] for r in rows] == [False, False, False]
