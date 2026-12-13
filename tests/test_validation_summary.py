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
