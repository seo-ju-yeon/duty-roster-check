from datetime import date, timedelta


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
