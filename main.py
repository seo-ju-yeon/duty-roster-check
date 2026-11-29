import csv
import tomllib
from pathlib import Path
from datetime import date, timedelta

from csv_readers import (
    read_nurses,
    read_schedule,
    read_requirements,
    read_unavailability,
)


def check_unavailable_assignments(schedule, unavailability, working_shifts):
    """입력 검사를 통과한 자료에서 근무 불가 날짜 배정 위반을 반환한다."""
    unavailable_keys = {
        (row["nurse_id"], row["date"])
        for row in unavailability
    }
    issues = []

    for row in schedule:
        key = (row["nurse_id"], row["date"])

        if key in unavailable_keys and row["shift"] in working_shifts:
            issues.append({
                "rule_id": "R_UNAVAILABLE",
                "nurse_id": row["nurse_id"],
                "date": row["date"],
                "shift": row["shift"],
                "actual": row["shift"],
                "expected": "O",
                "reason": f"근무 불가 날짜에 {row['shift']}가 배정됐습니다.",
            })

    return issues


def check_min_staff(schedule, requirements, working_shifts):
    """입력 검사를 통과한 자료에서 최소 인원 부족 사건을 반환한다."""
    assigned_nurses = {}

    for row in schedule:
        if row["shift"] in working_shifts:
            key = (row["date"], row["shift"])

            if key not in assigned_nurses:
                assigned_nurses[key] = set()

            assigned_nurses[key].add(row["nurse_id"])

    issues = []

    for requirement in requirements:
        date_text = requirement["date"]
        shift = requirement["shift"]
        key = (date_text, shift)

        actual = len(assigned_nurses.get(key, set()))
        minimum = int(requirement["min_staff"])

        if actual < minimum:
            shortage = minimum - actual
            issues.append({
                "rule_id": "R_MIN_STAFF",
                "nurse_id": "",
                "date": date_text,
                "shift": shift,
                "actual": actual,
                "expected": f">={minimum}",
                "reason": (
                    f"최소 {minimum}명이나 실제 {actual}명으로 "
                    f"{shortage}명 부족합니다."
                ),
            })

    return issues


def check_max_consecutive_work_days(
    schedule,
    working_shifts,
    max_consecutive_work_days,
):
    """입력 검사를 통과한 근무표에서 연속 근무 초과 구간을 반환한다."""
    work_dates_by_nurse = {}

    for row in schedule:
        if row["shift"] in working_shifts:
            nurse_id = row["nurse_id"]

            if nurse_id not in work_dates_by_nurse:
                work_dates_by_nurse[nurse_id] = []

            work_dates_by_nurse[nurse_id].append(
                date.fromisoformat(row["date"])
            )

    issues = []

    for nurse_id in sorted(work_dates_by_nurse):
        periods = []
        period = []

        for work_date in sorted(work_dates_by_nurse[nurse_id]):
            if period and work_date - period[-1] != timedelta(days=1):
                periods.append(period)
                period = []

            period.append(work_date)

        if period:
            periods.append(period)

        for period in periods:
            actual = len(period)

            if actual > max_consecutive_work_days:
                issues.append({
                    "rule_id": "R_MAX_CONSECUTIVE",
                    "nurse_id": nurse_id,
                    "date": period[0].isoformat(),
                    "end_date": period[-1].isoformat(),
                    "shift": "",
                    "actual": actual,
                    "expected": f"<={max_consecutive_work_days}",
                    "reason": (
                        f"{actual}일 연속 근무해 "
                        f"상한 {max_consecutive_work_days}일을 초과했습니다."
                    ),
                })

    return issues


def check_forbidden_transitions(schedule, forbidden_transitions):
    """입력 검사를 통과한 근무표에서 금지된 근무 전환을 반환한다."""
    forbidden_pairs = {
        tuple(pair) for pair in forbidden_transitions
    }
    ordered_rows = sorted(
        schedule,
        key=lambda row: (row["nurse_id"], row["date"]),
    )
    issues = []

    for previous, current in zip(ordered_rows, ordered_rows[1:]):
        if previous["nurse_id"] != current["nurse_id"]:
            continue

        previous_date = date.fromisoformat(previous["date"])
        current_date = date.fromisoformat(current["date"])

        if current_date - previous_date != timedelta(days=1):
            continue

        transition = (previous["shift"], current["shift"])

        if transition in forbidden_pairs:
            transition_text = f"{previous['shift']}->{current['shift']}"
            issues.append({
                "rule_id": "R_FORBIDDEN_TRANSITION",
                "nurse_id": current["nurse_id"],
                "date": current["date"],
                "shift": current["shift"],
                "actual": transition_text,
                "expected": f"not_{transition_text}",
                "reason": (
                    f"전날 {previous['shift']} 다음 날 "
                    f"{current['shift']}는 금지 전환입니다."
                ),
            })

    return issues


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


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent

    config_path = project_dir / "config.toml"
    with open(config_path, mode="rb") as file:
        config = tomllib.load(file)

    allowed_shifts = config["rules"]["allowed_shifts"]
    # 작은 테스트용 설정 묶음을 가져옴
    dataset_config = config["datasets"]["small"]

    start_date = date.fromisoformat(dataset_config["start_date"])
    end_date = date.fromisoformat(dataset_config["end_date"])

    # 간호사 목록 읽기
    nurses_path = project_dir / "data" / "fixtures" / "small" / "nurses.csv"
    nurses = read_nurses(nurses_path)

    expected_nurse_count = dataset_config["nurse_count"]
    actual_nurse_count = len(nurses)
    registered_nurse_ids = {nurse["nurse_id"] for nurse in nurses}

    if actual_nurse_count != expected_nurse_count:
        raise ValueError(
            "입력 오류: 간호사 기준 목록의 인원수가 설정과 다릅니다. "
            f"기준 {expected_nurse_count}명, 실제 {actual_nurse_count}명"
        )

    print(f"읽은 간호사 행 수: {len(nurses)}")
    if nurses:
        print(f"첫 번째 간호사 행: {nurses[0]}")
    else:
        print("읽은 간호사 데이터 행이 없습니다.")

    # 근무표 읽기
    schedule_path = project_dir / "data" / "fixtures" / "small" / "base" / "schedule.csv"
    # schedule_path = project_dir / "data/fixtures/small/cases/forbidden_transition.csv"
    # schedule_path = project_dir / "data/fixtures/small/cases/consecutive.csv"
    # schedule_path = project_dir / "data/fixtures/small/cases/understaffed.csv"
    # schedule_path = project_dir / "data/fixtures/small/cases/unavailable.csv"
    schedule = read_schedule(
        schedule_path,
        allowed_shifts,
        start_date,
        end_date,
        registered_nurse_ids,
    )

    print(f"읽은 행 수: {len(schedule)}")
    if schedule:
        print(f"첫 번째 행: {schedule[0]}")
    else:
        print("읽은 데이터 행이 없습니다.")

    requirements_path = project_dir / "data/fixtures/small/requirements.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/missing_date_shift.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/duplicate_date_shift.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/decimal_min_staff.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/negative_min_staff.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/excess_min_staff.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/date_before_period.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/date_after_period.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/invalid_date.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/invalid_date_format.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/invalid_shift.csv"

    working_shifts = config["rules"]["working_shifts"]
    requirements = read_requirements(
        requirements_path,
        working_shifts,
        start_date,
        end_date,
        actual_nurse_count,
    )

    print(f"읽은 필요 인원 행 수: {len(requirements)}")
    if requirements:
        print(f"첫 번째 필요 인원 행: {requirements[0]}")

    unavailability_path = project_dir / "data/fixtures/small/unavailability.csv"
    unavailability = read_unavailability(
        unavailability_path,
        start_date,
        end_date,
        registered_nurse_ids,
    )

    print(f"읽은 근무 불가 날짜 행 수: {len(unavailability)}")
    if unavailability:
        print(f"첫 번째 근무 불가 날짜 행: {unavailability[0]}")

    unavailable_issues = check_unavailable_assignments(
        schedule,
        unavailability,
        working_shifts,
    )

    print(f"근무 불가 날짜 배정 위반 수: {len(unavailable_issues)}")
    for issue in unavailable_issues:
        print(
            f"{issue['rule_id']} | {issue['nurse_id']} | "
            f"{issue['date']} | {issue['shift']} | {issue['reason']}"
        )

    min_staff_issues = check_min_staff(
        schedule,
        requirements,
        working_shifts,
    )

    print(f"최소 인원 부족 위반 수: {len(min_staff_issues)}")
    for issue in min_staff_issues:
        print(
            f"{issue['rule_id']} | {issue['date']} | "
            f"{issue['shift']} | {issue['reason']}"
        )

    max_consecutive_work_days = dataset_config["max_consecutive_work_days"]

    consecutive_issues = check_max_consecutive_work_days(
        schedule,
        working_shifts,
        max_consecutive_work_days,
    )

    print(f"연속 근무일 초과 위반 수: {len(consecutive_issues)}")
    for issue in consecutive_issues:
        print(
            f"{issue['rule_id']} | {issue['nurse_id']} | "
            f"{issue['date']} ~ {issue['end_date']} | {issue['reason']}"
        )

    forbidden_transitions = config["rules"]["forbidden_transitions"]

    transition_issues = check_forbidden_transitions(
        schedule,
        forbidden_transitions,
    )

    print(f"금지 근무 전환 위반 수: {len(transition_issues)}")
    for issue in transition_issues:
        print(
            f"{issue['rule_id']} | {issue['nurse_id']} | "
            f"{issue['date']} | {issue['actual']} | {issue['reason']}"
        )

    assignment_issues = (
        unavailable_issues
        + min_staff_issues
        + consecutive_issues
        + transition_issues
    )

    output_path = (
        project_dir
        / "outputs"
        / "small"
        / f"{schedule_path.stem}_assignment_issues.csv"
    )

    save_assignment_issues(
        output_path,
        assignment_issues,
        schedule_path.relative_to(project_dir),
    )

    print(f"전체 배정 위반 사건 수: {len(assignment_issues)}")
    print(f"배정 위반 결과 저장: {output_path}")
