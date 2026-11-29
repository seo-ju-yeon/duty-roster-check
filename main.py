import csv
import tomllib
from pathlib import Path
from datetime import date, timedelta


# 간호사 목록을 읽음
def read_nurses(file_path):
    """간호사 CSV를 읽어 각 행을 딕셔너리로 담은 리스트를 반환한다."""
    with open(file_path, mode="r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames

        if fieldnames is None:
            raise ValueError("입력 오류: 간호사 CSV 파일에 헤더가 없습니다.")

        if "nurse_id" not in fieldnames:
            raise ValueError("입력 오류: 간호사 CSV에 필수 열이 없습니다: nurse_id")

        seen_columns = set()
        duplicate_columns = []

        for column in fieldnames:
            if column in seen_columns:
                if column not in duplicate_columns:
                    duplicate_columns.append(column)
            else:
                seen_columns.add(column)

        if duplicate_columns:
            duplicate_text = ", ".join(duplicate_columns)
            raise ValueError(
                f"입력 오류: 간호사 CSV에 중복된 열 이름이 있습니다: {duplicate_text}"
            )

        nurses = []
        seen_nurse_ids = set()

        for row in reader:
            if None in row:
                raise ValueError(
                    f"입력 오류: 간호사 CSV {reader.line_num}번째 줄의 "
                    "값 개수가 헤더의 열 개수보다 많습니다."
                )

            if None in row.values():
                raise ValueError(
                    f"입력 오류: 간호사 CSV {reader.line_num}번째 줄의 "
                    "값 개수가 헤더의 열 개수보다 적습니다."
                )

            nurse_id = row["nurse_id"]

            if nurse_id.strip() == "":
                raise ValueError(
                    f"입력 오류: 간호사 CSV {reader.line_num}번째 줄의 "
                    "필수값이 비어 있습니다: nurse_id"
                )

            if nurse_id in seen_nurse_ids:
                raise ValueError(
                    f"입력 오류: 간호사 CSV {reader.line_num}번째 줄의 "
                    f"간호사 ID가 중복입니다: {nurse_id}"
                )

            seen_nurse_ids.add(nurse_id)

            nurses.append(row)

    return nurses


# file_path: 읽을 근무표 파일의 경로
# allowed_shifts: 허용된 근무 상태 목록
def read_schedule(file_path, allowed_shifts, start_date, end_date, registered_nurse_ids):
    """CSV의 입력 구조, 필수값, 근무 상태를 확인하고 행 목록을 반환한다."""
    required_columns = ["nurse_id", "date", "shift"]

    if start_date > end_date:
        raise ValueError("설정 오류: 검사 시작일이 종료일보다 늦습니다.")

    with open(file_path, mode="r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames

        if fieldnames is None:
            raise ValueError("입력 오류: CSV 파일에 헤더가 없습니다.")

        missing_columns = []

        for column in required_columns:
            if column not in fieldnames:
                missing_columns.append(column)

        if missing_columns:
            missing_text = ", ".join(missing_columns)
            raise ValueError(f"입력 오류: 필수 열이 없습니다: {missing_text}")

        seen_columns = set()
        duplicate_columns = []

        for column in fieldnames:
            if column in seen_columns:
                if column not in duplicate_columns:
                    duplicate_columns.append(column)
            else:
                seen_columns.add(column)

        if duplicate_columns:
            duplicate_text = ", ".join(duplicate_columns)
            raise ValueError(f"입력 오류: 중복된 열 이름이 있습니다: {duplicate_text}")

        rows = []
        row_line_numbers = []

        for row in reader:
            if None in row:
                raise ValueError(
                    f"입력 오류: CSV {reader.line_num}번째 줄의 "
                    "값 개수가 헤더의 열 개수보다 많습니다."
                )

            if None in row.values():
                raise ValueError(
                    f"입력 오류: CSV {reader.line_num}번째 줄의 "
                    "값 개수가 헤더의 열 개수보다 적습니다."
                )

            for column in required_columns:
                value = row[column]

                if value.strip() == "":
                    raise ValueError(
                        f"입력 오류: CSV {reader.line_num}번째 줄의 "
                        f"필수값이 비어 있습니다: {column}"
                    )

            shift = row["shift"]

            if shift not in allowed_shifts:
                allowed_text = ", ".join(allowed_shifts)
                raise ValueError(
                    f"입력 오류: CSV {reader.line_num}번째 줄의 "
                    f"허용되지 않은 근무 상태입니다: {shift!r} "
                    f"(허용값: {allowed_text})"
                )

            date_text = row["date"]

            try:
                schedule_date = date.fromisoformat(date_text)
            except ValueError:
                raise ValueError(
                    f"입력 오류: CSV {reader.line_num}번째 줄의 "
                    f"날짜가 올바르지 않습니다: {date_text!r} "
                    "(YYYY-MM-DD 형식의 실제 날짜가 필요합니다.)"
                )

            if schedule_date.isoformat() != date_text:
                raise ValueError(
                    f"입력 오류: CSV {reader.line_num}번째 줄의 "
                    f"날짜 형식이 YYYY-MM-DD가 아닙니다: {date_text!r}"
                )

            if not start_date <= schedule_date <= end_date:
                raise ValueError(
                    f"입력 오류: CSV {reader.line_num}번째 줄의 "
                    f"날짜가 검사 기간 밖입니다: {date_text!r} "
                    f"(검사 기간: {start_date} ~ {end_date})"
                )

            nurse_id = row["nurse_id"]

            if nurse_id not in registered_nurse_ids:
                raise ValueError(
                    f"입력 오류: 근무표 CSV {reader.line_num}번째 줄의 "
                    f"간호사 ID가 기준 목록에 없습니다: {nurse_id!r}"
                )

            rows.append(row)
            row_line_numbers.append(reader.line_num)

    first_line_by_key = {}

    for row, line_number in zip(rows, row_line_numbers):
        nurse_id = row["nurse_id"]
        date_text = row["date"]
        key = (nurse_id, date_text)

        if key in first_line_by_key:
            first_line = first_line_by_key[key]
            raise ValueError(
                f"입력 오류: 근무표 CSV {line_number}번째 줄의 "
                f"간호사·날짜 기록이 중복입니다: {nurse_id}, {date_text} "
                f"(첫 기록: {first_line}번째 줄)"
            )

        first_line_by_key[key] = line_number

    day_count = (end_date - start_date).days + 1

    for nurse_id in sorted(registered_nurse_ids):
        for day_offset in range(day_count):
            expected_date = start_date + timedelta(days=day_offset)
            date_text = expected_date.isoformat()

            if (nurse_id, date_text) not in first_line_by_key:
                raise ValueError(
                    f"입력 오류: 근무표에 {nurse_id}의 {date_text} 기록이 없습니다."
                )

    return rows


def read_requirements(file_path, working_shifts, start_date, end_date, nurse_count):
    """입력값과 날짜·근무조 중복·누락을 확인하고 필요 인원 CSV의 행을 반환한다."""
    required_columns = ["date", "shift", "min_staff"]

    if start_date > end_date:
        raise ValueError("설정 오류: 검사 시작일이 종료일보다 늦습니다.")

    with open(file_path, mode="r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames

        if fieldnames is None:
            raise ValueError("입력 오류: 필요 인원 CSV에 헤더가 없습니다.")

        missing_columns = []
        for column in required_columns:
            if column not in fieldnames:
                missing_columns.append(column)

        if missing_columns:
            missing_text = ", ".join(missing_columns)
            raise ValueError(
                f"입력 오류: 필요 인원 CSV에 필수 열이 없습니다: {missing_text}"
            )

        seen_columns = set()
        duplicate_columns = []

        for column in fieldnames:
            if column in seen_columns:
                if column not in duplicate_columns:
                    duplicate_columns.append(column)
            else:
                seen_columns.add(column)

        if duplicate_columns:
            duplicate_text = ", ".join(duplicate_columns)
            raise ValueError(
                f"입력 오류: 필요 인원 CSV에 중복된 열 이름이 있습니다: {duplicate_text}"
            )

        rows = []
        row_line_numbers = []

        for row in reader:
            if None in row:
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                    "값 개수가 헤더의 열 개수보다 많습니다."
                )

            if None in row.values():
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                    "값 개수가 헤더의 열 개수보다 적습니다."
                )

            for column in required_columns:
                if row[column].strip() == "":
                    raise ValueError(
                        f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                        f"필수값이 비어 있습니다: {column}"
                    )

            shift = row["shift"]
            if shift not in working_shifts:
                allowed_text = ", ".join(working_shifts)
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                    f"허용되지 않은 근무조입니다: {shift!r} "
                    f"(허용값: {allowed_text})"
                )

            date_text = row["date"]

            try:
                requirement_date = date.fromisoformat(date_text)
            except ValueError:
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                    f"날짜가 올바르지 않습니다: {date_text!r} "
                    "(YYYY-MM-DD 형식의 실제 날짜가 필요합니다.)"
                )

            if requirement_date.isoformat() != date_text:
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                    f"날짜 형식이 YYYY-MM-DD가 아닙니다: {date_text!r}"
                )

            if not start_date <= requirement_date <= end_date:
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                    f"날짜가 검사 기간 밖입니다: {date_text!r} "
                    f"(검사 기간: {start_date} ~ {end_date})"
                )

            min_staff_text = row["min_staff"]

            if not min_staff_text.isascii() or not min_staff_text.isdecimal():
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                    f"최소 필요 인원은 0 이상의 정수로 작성해야 합니다: "
                    f"{min_staff_text!r}"
                )

            min_staff = int(min_staff_text)

            if min_staff > nurse_count:
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV {reader.line_num}번째 줄의 "
                    f"최소 필요 인원이 기준 간호사 수를 초과합니다: "
                    f"{min_staff}명 (기준 간호사 수: {nurse_count}명)"
                )

            rows.append(row)
            row_line_numbers.append(reader.line_num)

    first_line_by_key = {}

    for row, line_number in zip(rows, row_line_numbers):
        date_text = row["date"]
        shift = row["shift"]
        key = (date_text, shift)

        if key in first_line_by_key:
            first_line = first_line_by_key[key]
            raise ValueError(
                f"입력 오류: 필요 인원 CSV {line_number}번째 줄의 "
                f"날짜·근무조 기록이 중복입니다: {date_text}, {shift} "
                f"(첫 기록: {first_line}번째 줄)"
            )

        first_line_by_key[key] = line_number

    day_count = (end_date - start_date).days + 1

    for day_offset in range(day_count):
        expected_date = start_date + timedelta(days=day_offset)
        date_text = expected_date.isoformat()

        for shift in working_shifts:
            if (date_text, shift) not in first_line_by_key:
                raise ValueError(
                    f"입력 오류: 필요 인원 CSV에 "
                    f"{date_text}의 {shift} 최소 인원 기록이 없습니다."
                )

    return rows


def read_unavailability(file_path, start_date, end_date, registered_nurse_ids):
    """입력값·간호사 참조·간호사와 날짜의 중복을 확인하고 행을 반환한다."""
    required_columns = ["nurse_id", "date"]

    if start_date > end_date:
        raise ValueError("설정 오류: 검사 시작일이 종료일보다 늦습니다.")

    with open(file_path, mode="r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames

        if fieldnames is None:
            raise ValueError("입력 오류: 근무 불가 날짜 CSV에 헤더가 없습니다.")

        missing_columns = []
        for column in required_columns:
            if column not in fieldnames:
                missing_columns.append(column)

        if missing_columns:
            missing_text = ", ".join(missing_columns)
            raise ValueError(
                f"입력 오류: 근무 불가 날짜 CSV에 필수 열이 없습니다: {missing_text}"
            )

        seen_columns = set()
        duplicate_columns = []

        for column in fieldnames:
            if column in seen_columns:
                if column not in duplicate_columns:
                    duplicate_columns.append(column)
            else:
                seen_columns.add(column)

        if duplicate_columns:
            duplicate_text = ", ".join(duplicate_columns)
            raise ValueError(
                f"입력 오류: 근무 불가 날짜 CSV에 "
                f"중복된 열 이름이 있습니다: {duplicate_text}"
            )

        rows = []
        row_line_numbers = []

        for row in reader:
            if None in row:
                raise ValueError(
                    f"입력 오류: 근무 불가 날짜 CSV {reader.line_num}번째 줄의 "
                    "값 개수가 헤더의 열 개수보다 많습니다."
                )

            if None in row.values():
                raise ValueError(
                    f"입력 오류: 근무 불가 날짜 CSV {reader.line_num}번째 줄의 "
                    "값 개수가 헤더의 열 개수보다 적습니다."
                )

            for column in required_columns:
                if row[column].strip() == "":
                    raise ValueError(
                        f"입력 오류: 근무 불가 날짜 CSV {reader.line_num}번째 줄의 "
                        f"필수값이 비어 있습니다: {column}"
                    )

            date_text = row["date"]

            try:
                unavailable_date = date.fromisoformat(date_text)
            except ValueError:
                raise ValueError(
                    f"입력 오류: 근무 불가 날짜 CSV {reader.line_num}번째 줄의 "
                    f"날짜가 올바르지 않습니다: {date_text!r} "
                    "(YYYY-MM-DD 형식의 실제 날짜가 필요합니다.)"
                )

            if unavailable_date.isoformat() != date_text:
                raise ValueError(
                    f"입력 오류: 근무 불가 날짜 CSV {reader.line_num}번째 줄의 "
                    f"날짜 형식이 YYYY-MM-DD가 아닙니다: {date_text!r}"
                )

            if not start_date <= unavailable_date <= end_date:
                raise ValueError(
                    f"입력 오류: 근무 불가 날짜 CSV {reader.line_num}번째 줄의 "
                    f"날짜가 검사 기간 밖입니다: {date_text!r} "
                    f"(검사 기간: {start_date} ~ {end_date})"
                )

            nurse_id = row["nurse_id"]

            if nurse_id not in registered_nurse_ids:
                raise ValueError(
                    f"입력 오류: 근무 불가 날짜 CSV {reader.line_num}번째 줄의 "
                    f"간호사 ID가 기준 목록에 없습니다: {nurse_id!r}"
                )

            rows.append(row)
            row_line_numbers.append(reader.line_num)

    first_line_by_key = {}

    for row, line_number in zip(rows, row_line_numbers):
        nurse_id = row["nurse_id"]
        date_text = row["date"]
        key = (nurse_id, date_text)

        if key in first_line_by_key:
            first_line = first_line_by_key[key]
            raise ValueError(
                f"입력 오류: 근무 불가 날짜 CSV {line_number}번째 줄의 "
                f"간호사·날짜 기록이 중복입니다: {nurse_id}, {date_text} "
                f"(첫 기록: {first_line}번째 줄)"
            )

        first_line_by_key[key] = line_number

    return rows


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
