from pathlib import Path

import pytest
import yaml

from app.rules import work_out_policy

CONTENT = Path(__file__).parent.parent / "content"
DAY_TOTALS = {0: 3, 1: 5}
DAY_ZERO_RULES = ["staff_exempt", "my_courses", "on_time"]
RULES_BY_DAY = {0: DAY_ZERO_RULES, 1: [*DAY_ZERO_RULES, "on_roster", "word_limit"]}
LISTED_PHRASES = [
    "I hope this helps!",
    "As an AI language model",
    "Delve into",
    "It is important to note that",
    "In today's fast-paced world",
]


def read_content(name):
    with open(CONTENT / name, encoding="utf-8") as file:
        return yaml.safe_load(file)


def read_story_papers():
    papers = []
    for path in sorted((CONTENT / "stories").glob("*.yaml")):
        papers.extend(read_content(f"stories/{path.name}")["papers"])

    return papers


DAYS = {day["day"]: day for day in read_content("week.yaml")["days"]}
STORY_PAPERS = read_story_papers()


# Stands in for the content loader (#14) until it is merged.
def build_rules_context(day):
    courses = {}
    for course in read_content("courses.yaml")["courses"]:
        deadlines = {item["day"]: item["deadline"] for item in course["assignments"]}
        courses[course["code"]] = {
            "deadline": deadlines[day],
            "word_limit": course["word_limit"],
            "library": course["library"],
        }
    roster = read_content("roster.yaml")["roster"]

    return {
        "courses": courses,
        "roster": {student["name"]: student["student_id"] for student in roster},
        "phrases": read_content("phrases.yaml")["phrases"],
    }


@pytest.mark.parametrize(
    "story_paper", STORY_PAPERS, ids=[paper["id"] for paper in STORY_PAPERS]
)
def test_written_policy_matches_the_rules(story_paper):
    day = story_paper["day"]
    rules_in_force = DAYS[day]["rules_in_force"]

    policy = work_out_policy(
        story_paper["paper"], rules_in_force, build_rules_context(day)
    )

    assert story_paper["answer_key"]["policy_says"] == policy


@pytest.mark.parametrize("day, rules", RULES_BY_DAY.items())
def test_day_has_its_rules_in_force(day, rules):
    assert DAYS[day]["rules_in_force"] == rules


@pytest.mark.parametrize("day, total", DAY_TOTALS.items())
def test_day_has_its_total_of_papers(day, total):
    story_count = len([paper for paper in STORY_PAPERS if paper["day"] == day])

    assert story_count + len(DAYS[day]["generated_papers"]) == total


def test_dana_mei_and_gus_have_their_first_papers():
    first_ids = {paper["id"] for paper in STORY_PAPERS if paper["day"] <= 1}

    assert first_ids == {"dana-day-0", "dana-day-1", "mei-day-1", "gus-day-1"}


def test_three_courses():
    assert len(read_content("courses.yaml")["courses"]) == 3


def test_the_five_listed_phrases():
    assert read_content("phrases.yaml")["phrases"] == LISTED_PHRASES


def test_day_one_memo_has_both_footnotes():
    memo = DAYS[1]["memo"]

    assert "portal had brief maintenance at 11:50 PM" in memo
    assert "ID errors in the S-412xx range" in memo
