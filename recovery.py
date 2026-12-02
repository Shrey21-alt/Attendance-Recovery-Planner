"""Two different recovery questions. Proposed owner: Arnav Chandra."""
from analysis import percentage
from validation import validate_subject


def consecutive_needed(subject):
    """Minimum next classes to attend to REACH target, bounded by remaining."""
    validate_subject(subject)
    attended = subject["attended"]
    held = subject["held"]
    target = subject["target"]
    for extra in range(subject["remaining"] + 1):
        total = held + extra
        if total > 0 and (attended + extra) * 100 >= target * total:
            return extra
    return None  # Not reachable within remaining classes; different from zero.


def semester_needed(subject):
    """Minimum remaining classes to attend to FINISH semester at target.

    All remaining classes occur, including those the student misses.
    """
    validate_subject(subject)
    final_total = subject["held"] + subject["remaining"]
    if final_total == 0:
        return None
    for attend in range(subject["remaining"] + 1):
        if (subject["attended"] + attend) * 100 >= subject["target"] * final_total:
            return attend
    return None


def recovery_plan(subject):
    validate_subject(subject)
    end_needed = semester_needed(subject)
    max_misses = None
    if end_needed is not None:
        max_misses = subject["remaining"] - end_needed
    return {
        "consecutive": consecutive_needed(subject),
        "semester": end_needed,
        "max_misses": max_misses,
        "best_final": percentage(subject["attended"] + subject["remaining"],
                                 subject["held"] + subject["remaining"]),
    }
