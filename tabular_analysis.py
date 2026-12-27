import pandas as pd


def create_schedule_dataframe(schedule):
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

    return schedule_df
