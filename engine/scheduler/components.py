from .intervals import section_conflict


def course_options(sections):
    by_id = {s["_id"]: s for s in sections}

    linked_ids = set()
    for s in sections:
        linked_ids.update(s["linked_component_ids"])

    options = []
    for s in sections:
        if s["_id"] in linked_ids or s["component"] in ("REC", "RCT"):
            continue

        if not s["linked_component_ids"]:
            options.append((s,))
            continue

        for linked_id in s["linked_component_ids"]:
            linked = by_id.get(linked_id)
            if linked is not None and not section_conflict(s, linked):
                options.append((s, linked))

    return options