from scheduler.components import course_options
from scheduler.intervals import Interval, section_conflict

def section(section_id, component="LEC", linked=(), day="Mon", start=600):
    return {
        "_id": section_id,
        "component": component,
        "linked_component_ids": list(linked),
        "meetings": [{"day": day, "start_min": start, "end_min": start + 75}],
    }

def ids(options):
    return [tuple(s["_id"] for s in option) for option in options]

def test_overlap():
    first = Interval("Mon", 660, 735)
    assert first.overlaps(Interval("Mon", 720, 795))
    assert not first.overlaps(Interval("Mon", 735, 810))
    assert not first.overlaps(Interval("Tue", 660, 735))

def test_lecture_pairs_one_recitation():
    sections = [
        section("L1", linked=["R1", "R2"]),
        section("R1", "REC", day="Thu"),
        section("R2", "REC", day="Fri"),
    ]
    assert ids(course_options(sections)) == [("L1", "R1"), ("L1", "R2")]

def test_standalone_lecture():
    assert ids(course_options([section("L1")])) == [("L1",)]

def test_section_no_times():
    assert not section_conflict({"meetings": []}, section("L1"))

def test_conflicting_recitation():
    sections = [
        section("L1", linked=["R1", "R2"]),
        section("R1", "REC", start=630),
        section("R2", "REC", day="Fri"),
    ]
    assert ids(course_options(sections)) == [("L1", "R2")]