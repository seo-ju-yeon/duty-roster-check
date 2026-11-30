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
