import csv


def save_assignment_issues(file_path, issues, schedule_file):
    """배정 위반 목록을 공통 열 구조의 CSV로 저장한다."""
    fieldnames = [
        "rule_id",
        "file",
        "nurse_id",
        "date",
        "end_date",
        "shift",
        "actual",
        "expected",
        "reason",
    ]

    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, mode="w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for issue in issues:
            writer.writerow({
                "file": str(schedule_file),
                **issue,
            })
