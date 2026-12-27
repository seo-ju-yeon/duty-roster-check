import pandas as pd


def create_schedule_dataframe(schedule, allowed_shifts):
    """입력 검사를 통과한 근무표를 분석용 DataFrame으로 변환한다."""
    schedule_df = pd.DataFrame(
        schedule,
        columns=["nurse_id", "date", "shift"],
        dtype="string",
    )

    schedule_df["date"] = pd.to_datetime(
        schedule_df["date"],
        format="%Y-%m-%d",
        errors="raise",
    )

    # 허용되지 않은 값이 범주형 변환 중 결측값으로 바뀌는 것을 방지
    if not schedule_df["shift"].isin(allowed_shifts).all():
        raise ValueError(
            "분석 오류: 허용되지 않은 근무 상태가 있습니다."
        )

    shift_dtype = pd.CategoricalDtype(
        categories=allowed_shifts,
        ordered=False,
    )

    schedule_df["shift"] = schedule_df["shift"].astype(shift_dtype)

    return schedule_df
