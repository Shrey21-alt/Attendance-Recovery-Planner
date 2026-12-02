"""CSV persistence and TXT summaries. Proposed owner: Daksh Singhal."""
import csv
from pathlib import Path

from analysis import attendance_status, display_percentage, percentage, summary_counts
from recovery import recovery_plan
from validation import FIELDS, validate_records


def load_records(path):
    path = Path(path)
    if not path.exists():
        return []
    records = []
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("CSV header must be: " + ",".join(FIELDS))
        for row_number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"CSV row {row_number}: wrong number of columns.")
            try:
                subject = {"name": row["name"]}
                for field in FIELDS[1:]:
                    subject[field] = int(row[field])
                records.append(subject)
            except ValueError as error:
                raise ValueError(f"CSV row {row_number}: counts and target must be integers.") from error
    validate_records(records)
    return records


def save_records(path, records):
    """Validate first, write a temporary file, then replace the old file."""
    validate_records(records)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(records)
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def subject_details(subject):
    """One explanation used by both the screen and the TXT export."""
    plan = recovery_plan(subject)
    lines = [
        subject["name"],
        f"Held: {subject['held']} | Attended: {subject['attended']} | Remaining: {subject['remaining']}",
        f"Current: {display_percentage(percentage(subject['attended'], subject['held']))} | Target: {subject['target']}%",
        "Status: " + attendance_status(subject),
    ]
    if plan["consecutive"] is None:
        lines.append("Reach target: not possible within remaining classes.")
    elif plan["consecutive"] == 0:
        lines.append("Reach target: already at or above target.")
    else:
        lines.append(f"Reach target: attend the next {plan['consecutive']} consecutive classes.")
    if plan["semester"] is None:
        lines.append("Finish at target: not possible with these class counts.")
    else:
        lines.append(f"Finish at target: attend at least {plan['semester']} of {subject['remaining']} remaining classes.")
        lines.append(f"Maximum misses among remaining classes: {plan['max_misses']} (end-of-semester target only).")
    lines.append("Best final percentage if all remaining classes are attended: " + display_percentage(plan["best_final"]))
    return "\n".join(lines)


def build_report(records):
    validate_records(records)
    lines = ["ATTENDANCE RECOVERY PLANNER", "=" * 30,
             "Targets are user-entered, not verified university rules.",
             "Forecasts assume the remaining class count is accurate.", ""]
    if not records:
        lines.append("No subjects saved.")
    for subject in records:
        lines.extend([subject_details(subject), ""])
    counts = summary_counts(records)
    lines.append("SUMMARY")
    for status, count in counts.items():
        lines.append(f"{status}: {count}")
    return "\n".join(lines) + "\n"


def export_report(path, records):
    text = build_report(records)
    Path(path).write_text(text, encoding="utf-8")
