import tomllib
import unittest
from datetime import date
from pathlib import Path

from csv_readers import read_requirements


class RequirementsInputErrorsTest(unittest.TestCase):
    def setUp(self):
        project_dir = Path(__file__).resolve().parents[1]
        self.data_dir = project_dir / "data/fixtures/small"

        with open(project_dir / "config.toml", mode="rb") as file:
            config = tomllib.load(file)

        dataset = config["datasets"]["small"]
        self.working_shifts = config["rules"]["working_shifts"]
        self.start_date = date.fromisoformat(dataset["start_date"])
        self.end_date = date.fromisoformat(dataset["end_date"])
        self.nurse_count = dataset["nurse_count"]

    def test_invalid_structure_cases(self):
        cases = [
            (
                "missing_column.csv",
                "입력 오류: 필요 인원 CSV에 "
                "필수 열이 없습니다: min_staff",
            ),
            (
                "duplicate_column.csv",
                "입력 오류: 필요 인원 CSV에 "
                "중복된 열 이름이 있습니다: min_staff",
            ),
            (
                "too_many_fields.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "값 개수가 헤더의 열 개수보다 많습니다.",
            ),
            (
                "too_few_fields.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "값 개수가 헤더의 열 개수보다 적습니다.",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                path = self.data_dir / "input_cases/requirements" / filename

                with self.assertRaises(ValueError) as caught:
                    read_requirements(
                        path,
                        self.working_shifts,
                        self.start_date,
                        self.end_date,
                        self.nurse_count,
                    )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )

    def test_valid_requirements(self):
        actual = read_requirements(
            self.data_dir / "requirements.csv",
            self.working_shifts,
            self.start_date,
            self.end_date,
            self.nurse_count,
        )

        self.assertEqual(len(actual), 9)

    def test_invalid_date_cases(self):
        cases = [
            (
                "invalid_date.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "날짜가 올바르지 않습니다: '2026-11-31' "
                "(YYYY-MM-DD 형식의 실제 날짜가 필요합니다.)",
            ),
            (
                "invalid_date_format.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "날짜 형식이 YYYY-MM-DD가 아닙니다: '20261101'",
            ),
            (
                "date_before_period.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "날짜가 검사 기간 밖입니다: '2026-10-31' "
                f"(검사 기간: {self.start_date} ~ {self.end_date})",
            ),
            (
                "date_after_period.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "날짜가 검사 기간 밖입니다: '2026-11-04' "
                f"(검사 기간: {self.start_date} ~ {self.end_date})",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                path = self.data_dir / "input_cases/requirements" / filename

                with self.assertRaises(ValueError) as caught:
                    read_requirements(
                        path,
                        self.working_shifts,
                        self.start_date,
                        self.end_date,
                        self.nurse_count,
                    )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )

    def test_invalid_key_cases(self):
        cases = [
            (
                "duplicate_date_shift.csv",
                "입력 오류: 필요 인원 CSV 11번째 줄의 "
                "날짜·근무조 기록이 중복입니다: 2026-11-01, D "
                "(첫 기록: 2번째 줄)",
            ),
            (
                "missing_date_shift.csv",
                "입력 오류: 필요 인원 CSV에 "
                "2026-11-01의 E 최소 인원 기록이 없습니다.",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                path = self.data_dir / "input_cases/requirements" / filename

                with self.assertRaises(ValueError) as caught:
                    read_requirements(
                        path,
                        self.working_shifts,
                        self.start_date,
                        self.end_date,
                        self.nurse_count,
                    )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )

    def test_invalid_value_cases(self):
        cases = [
            (
                "empty_min_staff.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "필수값이 비어 있습니다: min_staff",
            ),
            (
                "invalid_shift.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "허용되지 않은 근무조입니다: 'O' "
                "(허용값: D, E, N)",
            ),
            (
                "decimal_min_staff.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "최소 필요 인원은 0 이상의 정수로 작성해야 합니다: '1.5'",
            ),
            (
                "negative_min_staff.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "최소 필요 인원은 0 이상의 정수로 작성해야 합니다: '-1'",
            ),
            (
                "excess_min_staff.csv",
                "입력 오류: 필요 인원 CSV 2번째 줄의 "
                "최소 필요 인원이 기준 간호사 수를 초과합니다: "
                "5명 (기준 간호사 수: 4명)",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                path = self.data_dir / "input_cases/requirements" / filename

                with self.assertRaises(ValueError) as caught:
                    read_requirements(
                        path,
                        self.working_shifts,
                        self.start_date,
                        self.end_date,
                        self.nurse_count,
                    )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )
