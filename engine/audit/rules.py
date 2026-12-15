"""Validation for the program documents in the requirements collection."""

import re


COURSE_CODE = re.compile(r"[A-Z][A-Z0-9]*-[A-Z]+ [0-9]+")
PROGRAM_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def validate_program(program):
    """Raise ValueError for a malformed program or any invalid nested rule."""
    if not isinstance(program, dict) or not isinstance(program.get("_id"), str):
        raise ValueError("A program needs a string ID")
    if not PROGRAM_ID.fullmatch(program["_id"]):
        raise ValueError("Use lowercase letters, digits and hyphens for program IDs")
    if not isinstance(program.get("name"), str) or not program["name"].strip():
        raise ValueError("Missing program name")
    validate_rule(program.get("rules"))


def validate_rule(rule):
    if not isinstance(rule, dict):
        raise ValueError("A rule must be an object")
    kind = rule.get("type")
    if kind == "course":
        code = rule.get("code")
        if not isinstance(code, str) or not COURSE_CODE.fullmatch(code):
            raise ValueError("Invalid course code")
        return
    if kind == "pattern":
        pattern = rule.get("pattern")
        if not isinstance(pattern, str) or not pattern.strip():
            raise ValueError("A pattern must be a nonempty string")
        return

    if kind not in ("all_of", "n_of", "credits_from"):
        raise ValueError("Unknown rule type")
    if "label" in rule and (not isinstance(rule["label"], str) or not rule["label"].strip()):
        raise ValueError("A label must be a nonempty string")
    children = rule.get("children")
    if not isinstance(children, list) or not children:
        raise ValueError("A group must contain at least one child")
    if kind != "all_of":
        field = "n" if kind == "n_of" else "credits"
        value = rule.get(field)
        if type(value) is not int or value < 1:
            raise ValueError(f"{field} must be a positive integer")
    for child in children:
        validate_rule(child)
