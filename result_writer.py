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


def save_validation_summary(file_path, summary):
    """검사 실행의 요약 결과 한 행을 CSV로 저장한다."""
    fieldnames = [
        "schedule_file",
        "input_status",
        "input_issue_count",
        "assignment_status",
        "assignment_issue_count",
        "input_error",
    ]

    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, mode="w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerow(summary)
