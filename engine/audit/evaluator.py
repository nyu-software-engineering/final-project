"""Build the ordered checklist returned by the engine's audit endpoint."""

import re

from .rules import validate_rule


def evaluate(rules, course_codes, credits):
    """Evaluate a rule tree using catalog credits keyed by course code."""
    validate_rule(rules)
    selected = set(course_codes)
    rows = []
    subtree_end = []

    def visit(rule):
        kind = rule["type"]
        if kind == "course":
            matches = selected.intersection([rule["code"]])
            return bool(matches), matches
        if kind == "pattern":
            pattern = re.compile(re.escape(rule["pattern"]).replace(r"\*", "."))
            matches = {code for code in selected if pattern.fullmatch(code)}
            return bool(matches), matches

        row = {}
        if "label" in rule:
            index = len(rows)
            rows.append(row)
            subtree_end.append(None)

        matches = set()
        met_children = 0
        matched_courses = set()
        for child in rule["children"]:
            met, codes = visit(child)
            matches.update(codes)
            if kind == "n_of" and child["type"] in ("pattern", "course"):
                matched_courses.update(codes)
            elif met:
                met_children += 1

        if kind == "credits_from":
            needed = rule["credits"]
            have = sum(credits.get(code, 0) for code in matches)
        elif kind == "n_of":
            needed = rule["n"]
            have = met_children + len(matched_courses)
        else:
            needed = len(rule["children"])
            have = met_children

        met = have >= needed
        if "label" in rule:
            subtree_end[index] = len(rows)
            row.update(
                label=rule["label"],
                needed=needed,
                have=have,
                status="met" if met else "partial" if have else "unmet",
                satisfied_by=sorted(matches),
                may_double_count=False,
            )
        return met, matches

    visit(rules)
    for row, end in zip(rows, subtree_end):
        codes = set(row["satisfied_by"])
        for other in rows[end:]:
            if not codes.isdisjoint(other["satisfied_by"]):
                row["may_double_count"] = other["may_double_count"] = True
    return rows
