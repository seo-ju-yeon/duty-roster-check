import csv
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
