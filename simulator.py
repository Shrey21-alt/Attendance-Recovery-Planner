"""Preview or record upcoming classes. Proposed owner: Vivek Arora."""
from validation import validate_subject


def simulate(subject, upcoming, attend):
    """Return a NEW record. Never change the original or write a file."""
    validate_subject(subject)
    if type(upcoming) is not int or not 1 <= upcoming <= subject["remaining"]:
        raise ValueError("Upcoming classes must be from 1 to the remaining count.")
    if type(attend) is not int or not 0 <= attend <= upcoming:
        raise ValueError("Classes attended must be from 0 to upcoming classes.")
    result = subject.copy()
    result["held"] += upcoming  # Includes attended AND missed classes.
    result["attended"] += attend
    result["remaining"] -= upcoming
    validate_subject(result)
    return result
