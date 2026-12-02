"""Run: python main.py. Proposed owner: Shrey Tomer (menu and validation).

Use --data examples/demo.csv for the supplied demonstration records.
"""
import argparse
import csv
from pathlib import Path

from analysis import attendance_status, display_percentage, percentage, summary_counts
from simulator import simulate
from storage import export_report, load_records, save_records, subject_details
from validation import MAX_CLASSES, validate_records, validate_subject


def ask_integer(prompt, minimum, maximum):
    while True:
        try:
            number = int(input(prompt))
            if minimum <= number <= maximum:
                return number
            print(f"Enter a whole number from {minimum} to {maximum}.")
        except ValueError:
            print("Please enter a whole number, such as 10.")


def enter_subject():
    name = input("Subject name: ").strip()
    held = ask_integer("Classes held: ", 0, MAX_CLASSES)
    attended = ask_integer("Classes attended: ", 0, held)
    remaining = ask_integer("Classes remaining: ", 0, MAX_CLASSES - held)
    target = ask_integer("Target percentage (1-100): ", 1, 100)
    subject = {"name": name, "held": held, "attended": attended,
               "remaining": remaining, "target": target}
    validate_subject(subject)
    return subject


def show_summary(records):
    if not records:
        print("No subjects yet. Choose 1 to add a subject.")
        return
    for number, subject in enumerate(records, start=1):
        current = display_percentage(percentage(subject["attended"], subject["held"]))
        print(f"{number}. {subject['name']}: {current} | Target {subject['target']}% | {attendance_status(subject)}")
    print("Summary:", summary_counts(records))


def choose_subject(records):
    if not records:
        raise ValueError("Add a subject first.")
    show_summary(records)
    return ask_integer("Choose subject number: ", 1, len(records)) - 1


def commit(path, proposed):
    # Save before updating the in-memory list, so a failed save changes neither.
    validate_records(proposed)
    save_records(path, proposed)
    print("Saved successfully.")
    return proposed


def main():
    parser = argparse.ArgumentParser(description="A local attendance recovery planner.")
    default_path = Path(__file__).resolve().parent / "data" / "subjects.csv"
    parser.add_argument("--data", type=Path, default=default_path, help="CSV file to use")
    args = parser.parse_args()
    path = args.data.resolve()
    try:
        records = load_records(path)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Cannot load data: {error}")
        print("The file was not changed. Correct the CSV or use a different --data path.")
        return 1

    print("ATTENDANCE RECOVERY PLANNER")
    print("Targets are configurable. Confirm your actual policy with your institution.")
    print(f"Data file: {path}")
    while True:
        print("\n1 Add subject          2 View attendance")
        print("3 Recovery plan        4 What-if simulation")
        print("5 Record new classes   6 Correct subject details")
        print("7 Delete subject       8 Export TXT report       0 Exit")
        try:
            choice = ask_integer("Choice: ", 0, 8)
            if choice == 0:
                print("Goodbye. All successful changes were already saved.")
                return 0
            if choice == 1:
                proposed = records + [enter_subject()]
                records = commit(path, proposed)
            elif choice == 2:
                show_summary(records)
            elif choice == 3:
                index = choose_subject(records)
                print("\n" + subject_details(records[index]))
            elif choice in [4, 5]:
                index = choose_subject(records)
                subject = records[index]
                if subject["remaining"] == 0:
                    print("No remaining classes. Correct the estimate first if it has changed.")
                    continue
                upcoming = ask_integer("How many classes occur? ", 1, subject["remaining"])
                attend = ask_integer("How many do you attend? ", 0, upcoming)
                result = simulate(subject, upcoming, attend)
                print("\n" + subject_details(result))
                if choice == 4:
                    print("Preview only. Your saved record has NOT changed.")
                elif input("Save these actual classes? (y/n): ").strip().lower() == "y":
                    proposed = records.copy()
                    proposed[index] = result
                    records = commit(path, proposed)
                else:
                    print("Update cancelled.")
            elif choice == 6:
                index = choose_subject(records)
                print("Current record:\n" + subject_details(records[index]))
                print("Enter corrected totals (not increments).")
                replacement = enter_subject()
                if input("Replace this record? (y/n): ").strip().lower() == "y":
                    proposed = records.copy()
                    proposed[index] = replacement
                    records = commit(path, proposed)
                else:
                    print("Correction cancelled.")
            elif choice == 7:
                index = choose_subject(records)
                if input(f"Delete {records[index]['name']}? (y/n): ").strip().lower() == "y":
                    proposed = records.copy()
                    proposed.pop(index)
                    records = commit(path, proposed)
                else:
                    print("Deletion cancelled.")
            elif choice == 8:
                output = path.parent / "attendance_report.txt"
                if output.exists():
                    answer = input("Replace the existing TXT report? (y/n): ").strip().lower()
                    if answer != "y":
                        print("Export cancelled.")
                        continue
                output.parent.mkdir(parents=True, exist_ok=True)
                export_report(output, records)
                print(f"Report written to: {output}")
        except (OSError, ValueError, csv.Error) as error:
            print(f"Operation could not be completed: {error}")
        except (EOFError, KeyboardInterrupt):
            print("\nExited. Previous successful saves are retained.")
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
