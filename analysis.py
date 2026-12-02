"""Current attendance and summary counts. Proposed owner: Shaurya Tyagi."""
from validation import validate_subject


def percentage(attended, held):
    """Call with validated counts. None means no classes have occurred."""
    if held == 0:
        return None
    return attended * 100 / held


def attendance_status(subject):
    validate_subject(subject)
    if subject["held"] == 0:
        return "No classes yet"
    # Compare exact integers, not the rounded percentage shown on screen.
    if subject["attended"] * 100 >= subject["target"] * subject["held"]:
        return "At or above target"
    return "Below target"


def summary_counts(records):
    counts = {"At or above target": 0, "Below target": 0, "No classes yet": 0}
    for subject in records:
        counts[attendance_status(subject)] += 1
    return counts


def display_percentage(value):
    if value is None:
        return "N/A"
    return f"{value:.2f}%"
