from dataclasses import dataclass

@dataclass(frozen=True)
class Interval:
    day: str
    start_min: int
    end_min: int

    def overlaps(self, other):
        return (
            self.day == other.day
            and self.start_min < other.end_min
            and other.start_min < self.end_min
        )

def section_interval(section):
    return [
        Interval(meet["day"], meet["start_min"], meet["end_min"])
        for meet in section["meetings"]
    ]

def section_conflict(classOne, classTwo):
    return any(
        a.overlaps(b)
        for a in section_interval(classOne)
        for b in section_interval(classTwo)
    )