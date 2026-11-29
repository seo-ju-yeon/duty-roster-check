import tomllib
import unittest
from datetime import date
from pathlib import Path

from csv_readers import read_nurses, read_schedule


class ScheduleInputErrorsTest(unittest.TestCase):
    def test_invalid_schedule_cases(self):
        project_dir = Path(__file__).resolve().parents[1]
        data_dir = project_dir / "data/fixtures/small"

        with open(project_dir / "config.toml", mode="rb") as file:
            config = tomllib.load(file)

        dataset_config = config["datasets"]["small"]
        start_date = date.fromisoformat(dataset_config["start_date"])
        end_date = date.fromisoformat(dataset_config["end_date"])
        allowed_shifts = config["rules"]["allowed_shifts"]

        nurses = read_nurses(data_dir / "nurses.csv")
        registered_nurse_ids = {
            nurse["nurse_id"] for nurse in nurses
        }

        cases = [
            (
                "unknown_nurse.csv",
                "입력 오류: 근무표 CSV 5번째 줄의 "
                "간호사 ID가 기준 목록에 없습니다: 'N99'",
            ),
            (
                "duplicate.csv",
                "입력 오류: 근무표 CSV 14번째 줄의 "
                "간호사·날짜 기록이 중복입니다: N01, 2026-11-01 "
                "(첫 기록: 2번째 줄)",
            ),
            (
                "missing.csv",
                "입력 오류: 근무표에 N01의 2026-11-03 기록이 없습니다.",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError) as caught:
                    read_schedule(
                        data_dir / "cases" / filename,
                        allowed_shifts,
                        start_date,
                        end_date,
                        registered_nurse_ids,
                    )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )
