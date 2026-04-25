"""Aggregate all deadlines from every program into a single sorted timeline."""
from __future__ import annotations

from models import Deadline, EligibilityResult


def collect(results: list[EligibilityResult]) -> list[Deadline]:
    all_deadlines: list[Deadline] = []
    for r in results:
        all_deadlines.extend(r.deadlines)
    return sorted(all_deadlines, key=lambda d: d.deadline_date)
