import csv
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from main import run_validation


class ValidationSummaryTest(unittest.TestCase):
    def test_fixed_case_summaries(self):
        project_dir = Path(__file__).resolve().parents[1]
        data_dir = project_dir / "data/fixtures/small"

        with open(
            data_dir / "expected_summary.csv",
            encoding="utf-8",
            newline="",
        ) as file:
            cases = list(csv.DictReader(file))

        self.assertEqual(len(cases), 8)

        columns = [
            "schedule_file",
            "input_status",
            "input_issue_count",
            "assignment_status",
            "assignment_issue_count",
            "input_error",
        ]
        comparison_columns = [
            "input_status",
            "input_issue_count",
            "assignment_status",
            "assignment_issue_count",
        ]

        for expected in cases:
            with self.subTest(case_id=expected["case_id"]):
                schedule_path = data_dir / expected["schedule_file"]

                with tempfile.TemporaryDirectory() as temporary_dir:
                    output_dir = Path(temporary_dir)

                    with redirect_stdout(StringIO()):
                        if expected["input_status"] == "INVALID":
                            with self.assertRaises(ValueError) as caught:
                                run_validation(
                                    project_dir,
                                    schedule_path,
                                    output_dir,
                                )
                        else:
                            run_validation(
                                project_dir,
                                schedule_path,
                                output_dir,
                            )

                    summary_path = (
                        output_dir / f"{schedule_path.stem}_summary.csv"
                    )
                    with open(
                        summary_path, encoding="utf-8", newline=""
                    ) as file:
                        reader = csv.DictReader(file)
                        self.assertEqual(reader.fieldnames, columns)
                        rows = list(reader)

                    self.assertEqual(len(rows), 1)
                    actual = rows[0]

                    for column in comparison_columns:
                        self.assertEqual(actual[column], expected[column])

                    self.assertEqual(
                        actual["schedule_file"],
                        str(schedule_path.relative_to(project_dir)),
                    )

                    if expected["input_status"] == "INVALID":
                        self.assertEqual(
                            actual["input_error"],
                            str(caught.exception),
                        )
                        self.assertEqual(
                            actual["assignment_issue_count"], ""
                        )
                        details_path = (
                            output_dir
                            / f"{schedule_path.stem}_assignment_issues.csv"
                        )
                        self.assertFalse(details_path.exists())
                    else:
                        self.assertEqual(actual["input_error"], "")

    def test_demo_schedule_summary(self):
        project_dir = Path(__file__).resolve().parents[1]
        data_dir = project_dir / "data/fixtures/demo"

        # 미리 정한 예상 결과를 읽음
        with open(
            data_dir / "expected_summary.csv",
            encoding="utf-8",
            newline="",
        ) as file:
            cases = list(csv.DictReader(file))

        self.assertEqual(len(cases), 1)
        expected = cases[0]
        schedule_path = data_dir / expected["schedule_file"]

        # 근무표의 실제 행 수를 예상 행 수와 비교
        with open(
            schedule_path,
            encoding="utf-8",
            newline="",
        ) as file:
            schedule_rows = list(csv.DictReader(file))

        self.assertEqual(
            len(schedule_rows),
            int(expected["expected_schedule_rows"]),
        )

        with tempfile.TemporaryDirectory() as temporary_dir:
            output_dir = Path(temporary_dir)

            # 대표 데이터 설정으로 전체 검사 실행
            with redirect_stdout(StringIO()):
                run_validation(
                    project_dir,
                    schedule_path,
                    output_dir,
                    dataset_name="demo",
                )

            # 실제 저장된 요약 CSV를 읽음
            summary_path = (
                output_dir / f"{schedule_path.stem}_summary.csv"
            )
            with open(
                summary_path,
                encoding="utf-8",
                newline="",
            ) as file:
                reader = csv.DictReader(file)

                self.assertEqual(
                    reader.fieldnames,
                    [
                        "schedule_file",
                        "input_status",
                        "input_issue_count",
                        "assignment_status",
                        "assignment_issue_count",
                        "input_error",
                    ],
                )
                actual_rows = list(reader)

            # 정확히 한 행이며, 각 값이 기대와 일치하는지 확인
            expected_row = {
                "schedule_file": str(
                    schedule_path.relative_to(project_dir)
                ),
                "input_status": expected["input_status"],
                "input_issue_count": expected["input_issue_count"],
                "assignment_status": expected["assignment_status"],
                "assignment_issue_count": (
                    expected["assignment_issue_count"]
                ),
                "input_error": "",
            }

            self.assertEqual(actual_rows, [expected_row])
