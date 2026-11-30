import unittest
from pathlib import Path

from csv_readers import read_nurses


class NursesInputErrorsTest(unittest.TestCase):
    def setUp(self):
        project_dir = Path(__file__).resolve().parents[1]
        self.test_dir = (
            project_dir
            / "data/fixtures/small/input_cases/nurses"
        )

    def test_invalid_nurse_cases(self):
        cases = [
            (
                "too_many_fields.csv",
                "입력 오류: 간호사 CSV 2번째 줄의 "
                "값 개수가 헤더의 열 개수보다 많습니다.",
            ),
            (
                "too_few_fields.csv",
                "입력 오류: 간호사 CSV 2번째 줄의 "
                "값 개수가 헤더의 열 개수보다 적습니다.",
            ),
            (
                "empty_nurse_id.csv",
                "입력 오류: 간호사 CSV 2번째 줄의 "
                "필수값이 비어 있습니다: nurse_id",
            ),
            (
                "duplicate_nurse_id.csv",
                "입력 오류: 간호사 CSV 5번째 줄의 "
                "간호사 ID가 중복입니다: N01",
            ),
        ]

        for filename, expected_message in cases:
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError) as caught:
                    read_nurses(self.test_dir / filename)

                self.assertEqual(
                    str(caught.exception),
                    expected_message,
                )

    def test_empty_optional_value(self):
        actual = read_nurses(self.test_dir / "empty_memo.csv")

        self.assertEqual(
            actual,
            [{"nurse_id": "N01", "memo": ""}],
        )
