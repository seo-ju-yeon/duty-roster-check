import tomllib
import unittest
from datetime import date
from pathlib import Path

from csv_readers import read_nurses, read_unavailability


class UnavailabilityInputErrorsTest(unittest.TestCase):
    def setUp(self):
        project_dir = Path(__file__).resolve().parents[1]
        self.data_dir = project_dir / "data/fixtures/small"
        self.test_dir = self.data_dir / "input_cases/unavailability"

        with open(project_dir / "config.toml", mode="rb") as file:
            config = tomllib.load(file)

        dataset = config["datasets"]["small"]
        self.start_date = date.fromisoformat(dataset["start_date"])
        self.end_date = date.fromisoformat(dataset["end_date"])

        nurses = read_nurses(self.data_dir / "nurses.csv")
        self.registered_nurse_ids = {
            nurse["nurse_id"] for nurse in nurses
        }

    def test_invalid_structure_cases(self):
        cases = [
            (
                "missing_column.csv",
                "입력 오류: 근무 불가 날짜 CSV에 "
                "필수 열이 없습니다: date",
            ),
            (
                "duplicate_column.csv",
                "입력 오류: 근무 불가 날짜 CSV에 "
                "중복된 열 이름이 있습니다: date",
            ),
            (
                "too_many_fields.csv",
                "입력 오류: 근무 불가 날짜 CSV 2번째 줄의 "
                "값 개수가 헤더의 열 개수보다 많습니다.",
            ),
            (
                "too_few_fields.csv",
                "입력 오류: 근무 불가 날짜 CSV 2번째 줄의 "
                "값 개수가 헤더의 열 개수보다 적습니다.",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError) as caught:
                    read_unavailability(
                        self.test_dir / filename,
                        self.start_date,
                        self.end_date,
                        self.registered_nurse_ids,
                    )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )

    def test_invalid_date_cases(self):
        cases = [
            (
                "invalid_date.csv",
                "입력 오류: 근무 불가 날짜 CSV 2번째 줄의 "
                "날짜가 올바르지 않습니다: '2026-11-31' "
                "(YYYY-MM-DD 형식의 실제 날짜가 필요합니다.)",
            ),
            (
                "invalid_date_format.csv",
                "입력 오류: 근무 불가 날짜 CSV 2번째 줄의 "
                "날짜 형식이 YYYY-MM-DD가 아닙니다: '20261102'",
            ),
            (
                "date_before_period.csv",
                "입력 오류: 근무 불가 날짜 CSV 2번째 줄의 "
                "날짜가 검사 기간 밖입니다: '2026-10-31' "
                f"(검사 기간: {self.start_date} ~ {self.end_date})",
            ),
            (
                "date_after_period.csv",
                "입력 오류: 근무 불가 날짜 CSV 2번째 줄의 "
                "날짜가 검사 기간 밖입니다: '2026-11-04' "
                f"(검사 기간: {self.start_date} ~ {self.end_date})",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError) as caught:
                    read_unavailability(
                        self.test_dir / filename,
                        self.start_date,
                        self.end_date,
                        self.registered_nurse_ids,
                    )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )

    def test_unknown_nurse_and_duplicate_cases(self):
        cases = [
            (
                "unknown_nurse.csv",
                "입력 오류: 근무 불가 날짜 CSV 2번째 줄의 "
                "간호사 ID가 기준 목록에 없습니다: 'N99'",
            ),
            (
                "duplicate_nurse_date.csv",
                "입력 오류: 근무 불가 날짜 CSV 3번째 줄의 "
                "간호사·날짜 기록이 중복입니다: N02, 2026-11-02 "
                "(첫 기록: 2번째 줄)",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError) as caught:
                    read_unavailability(
                        self.test_dir / filename,
                        self.start_date,
                        self.end_date,
                        self.registered_nurse_ids,
                    )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )

    def test_valid_unavailability(self):
        actual = read_unavailability(
            self.data_dir / "unavailability.csv",
            self.start_date,
            self.end_date,
            self.registered_nurse_ids,
        )

        self.assertEqual(
            actual,
            [{"nurse_id": "N02", "date": "2026-11-02"}],
        )

    def test_header_only_unavailability(self):
        actual = read_unavailability(
            self.test_dir / "header_only.csv",
            self.start_date,
            self.end_date,
            self.registered_nurse_ids,
        )

        self.assertEqual(actual, [])

    def test_missing_required_values(self):
        cases = [
            ("empty_nurse_id.csv", "nurse_id"),
            ("empty_date.csv", "date"),
        ]

        for filename, missing_column in cases:
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError) as caught:
                    read_unavailability(
                        self.test_dir / filename,
                        self.start_date,
                        self.end_date,
                        self.registered_nurse_ids,
                    )

                expected_message = (
                    "입력 오류: 근무 불가 날짜 CSV 2번째 줄의 "
                    f"필수값이 비어 있습니다: {missing_column}"
                )

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )
