import pytest

from audit.rules import validate_program, validate_rule


COURSE = {"type": "course", "code": "CSCI-UA 202"}
PATTERN = {"type": "pattern", "pattern": "CSCI-UA 4**"}


def test_valid_nested_program():
    validate_program({
        "_id": "cs-ba-cas",
        "name": "Computer Science BA (CAS)",
        "rules": {
            "type": "all_of", "label": "Major", "children": [
                COURSE,
                {"type": "n_of", "n": 2, "children": [PATTERN]},
                {"type": "credits_from", "credits": 4, "children": [COURSE]},
            ],
        },
    })


@pytest.mark.parametrize("program", [
    None, {"_id": 2}, {"_id": "CS BA"}, {"_id": "cs", "name": " "},
    {"_id": "cs", "name": "Computer Science"},
])
def test_bad_program(program):
    with pytest.raises(ValueError):
        validate_program(program)


@pytest.mark.parametrize("rule", [
    {}, None, {"type": "course", "code": "csci-ua 202"},
    {"type": "pattern", "pattern": ""},
    {"type": "all_of", "label": 2, "children": [COURSE]},
    {"type": "all_of", "children": []},
    {"type": "all_of", "children": [COURSE, {"type": "unknown"}]},
    {"type": "n_of", "n": True, "children": [COURSE]},
    {"type": "n_of", "n": 0, "children": [COURSE]},
    {"type": "credits_from", "credits": 1.5, "children": [PATTERN]},
])
def test_bad_rule(rule):
    with pytest.raises(ValueError):
        validate_rule(rule)
