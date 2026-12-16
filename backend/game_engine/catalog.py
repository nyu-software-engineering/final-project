"""Version-one prompts in play order. All answer keys stay on the server."""

from dataclasses import dataclass


def normalize(answer: str) -> str:
    """Ignore casing and whitespace differences while retaining punctuation."""
    return " ".join(answer.casefold().split())


@dataclass(frozen=True)
class Question:
    """Each alias group corresponds to one curated rarity tier."""

    key: str
    prompt: str
    tiers: tuple[tuple[str, ...], ...]

    def score(self, answer: str) -> int:
        """Match one complete normalized answer; unlisted answers earn zero."""
        candidate = normalize(answer)
        for points, aliases in zip((10, 15, 30, 60, 85, 100), self.tiers, strict=True):
            if candidate in aliases:
                return points
        return 0


QUESTIONS = (
    Question(
        "language",
        "Name a programming language.",
        (
            ("python", "python3", "python 3", "java", "javascript", "js"),
            ("c", "ruby"),
            ("c++", "cpp"),
            ("c#", "c sharp"),
            ("haskell",),
            ("prolog", "swi-prolog"),
        ),
    ),
    Question(
        "hardware",
        "Name a hardware component inside a computer.",
        (
            ("cpu", "central processing unit", "processor"),
            ("ram", "random access memory"),
            ("gpu", "graphics processing unit"),
            ("ssd", "solid-state drive", "solid state drive"),
            ("nic", "network interface card"),
            ("tpm", "trusted platform module"),
        ),
    ),
    Question(
        "structure",
        "Name a data structure.",
        (
            ("array",),
            ("stack",),
            ("queue",),
            ("hash table", "hashtable", "hash map", "hashmap"),
            ("trie", "prefix tree"),
            ("fenwick tree", "binary indexed tree"),
        ),
    ),
    Question(
        "sort",
        "Name a sorting algorithm.",
        (
            ("bubble sort", "bubblesort"),
            ("insertion sort",),
            ("merge sort", "mergesort"),
            ("quicksort", "quick sort"),
            ("radix sort",),
            ("timsort", "tim sort"),
        ),
    ),
    Question(
        "protocol",
        "Name a network protocol.",
        (
            ("http", "hypertext transfer protocol"),
            ("tcp", "transmission control protocol"),
            ("dns", "domain name system"),
            ("udp", "user datagram protocol"),
            ("bgp", "border gateway protocol"),
            ("sctp", "stream control transmission protocol"),
        ),
    ),
    Question(
        "scheduling",
        "Name a CPU scheduling algorithm.",
        (
            ("round robin", "round-robin", "rr"),
            ("first come first served", "first-come, first-served", "fcfs"),
            ("shortest job first", "sjf"),
            ("shortest remaining time first", "srtf"),
            ("multilevel feedback queue", "mlfq"),
            ("earliest deadline first", "edf"),
        ),
    ),
    Question(
        "collection",
        "Name a garbage collection or automatic memory reclamation technique.",
        (
            ("reference counting", "refcounting"),
            ("mark and sweep", "mark-and-sweep"),
            ("mark and compact", "mark-compact"),
            ("semispace copying", "semi-space copying"),
            ("generational collection", "generational gc"),
            ("trial deletion", "trial-deletion"),
        ),
    ),
)
