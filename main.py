import tomllib
from pathlib import Path
from datetime import date

from assignment_checks import (
    check_unavailable_assignments,
    check_min_staff,
    check_max_consecutive_work_days,
    check_forbidden_transitions,
)

from csv_readers import (
    read_nurses,
    read_schedule,
    read_requirements,
    read_unavailability,
)
from result_writer import save_assignment_issues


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
    # nurses_path = project_dir / "data/fixtures/small/input_cases/nurses/too_many_fields.csv"
    # nurses_path = project_dir / "data/fixtures/small/input_cases/nurses/too_few_fields.csv"
    # nurses_path = project_dir / "data/fixtures/small/input_cases/nurses/empty_nurse_id.csv"
    # nurses_path = project_dir / "data/fixtures/small/input_cases/nurses/duplicate_nurse_id.csv"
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
    # schedule_path = project_dir / "data/fixtures/small/cases/unknown_nurse.csv"
    # schedule_path = project_dir / "data/fixtures/small/cases/duplicate.csv"
    # schedule_path = project_dir / "data/fixtures/small/cases/missing.csv"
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
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/missing_column.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/duplicate_column.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/too_many_fields.csv"
    # requirements_path = project_dir / "data/fixtures/small/input_cases/requirements/too_few_fields.csv"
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
