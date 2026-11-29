import csv
import tempfile
import tomllib
import unittest
from pathlib import Path

from assignment_checks import (
    check_unavailable_assignments,
    check_min_staff,
    check_max_consecutive_work_days,
    check_forbidden_transitions,
)
from result_writer import save_assignment_issues


class AssignmentResultsTest(unittest.TestCase):
    def test_assignment_result_csv(self):
        cases = [
            ("base", "base/schedule.csv", 0),
            ("unavailable", "cases/unavailable.csv", 1),
            ("understaffed", "cases/understaffed.csv", 1),
            ("consecutive", "cases/consecutive.csv", 1),
            ("forbidden_transition", "cases/forbidden_transition.csv", 2),
        ]

        for case_id, schedule_file, expected_count in cases:
            with self.subTest(case_id=case_id):
                self.check_case_result(
                    case_id,
                    schedule_file,
                    expected_count,
                )

    def check_case_result(self, case_id, schedule_file, expected_count):
        project_dir = Path(__file__).resolve().parents[1]
        data_dir = project_dir / "data/fixtures/small"

        def read_csv(path):
            with open(path, encoding="utf-8", newline="") as file:
                return list(csv.DictReader(file))

        with open(project_dir / "config.toml", mode="rb") as file:
            config = tomllib.load(file)

        schedule = read_csv(data_dir / schedule_file)
        requirements = read_csv(data_dir / "requirements.csv")
        unavailability = read_csv(data_dir / "unavailability.csv")
        working_shifts = config["rules"]["working_shifts"]

        issues = (
            check_unavailable_assignments(
                schedule, unavailability, working_shifts
            )
            + check_min_staff(schedule, requirements, working_shifts)
            + check_max_consecutive_work_days(
                schedule,
                working_shifts,
                config["datasets"]["small"]["max_consecutive_work_days"],
            )
            + check_forbidden_transitions(
                schedule,
                config["rules"]["forbidden_transitions"],
            )
        )

        columns = [
            "rule_id", "file", "nurse_id", "date", "end_date",
            "shift", "actual", "expected", "reason",
        ]

        with tempfile.TemporaryDirectory() as temporary_dir:
            output_path = Path(temporary_dir) / "assignment_issues.csv"
            save_assignment_issues(
                output_path,
                issues,
                Path("data/fixtures/small") / schedule_file,
            )
            with open(output_path, encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                self.assertEqual(reader.fieldnames, columns)
                actual = list(reader)

        expected = [
            row
            for row in read_csv(data_dir / "expected_issues.csv")
            if row["case_id"] == case_id
            and row["category"] == "assignment"
        ]

        for row in expected:
            row["file"] = str(Path("data/fixtures/small") / row["file"])

        def comparable_row(row):
            result = {column: row[column] for column in columns}
            result["reason"] = result["reason"].removesuffix(".")
            return result

        self.assertEqual(len(actual), expected_count)
        self.assertCountEqual(
            [comparable_row(row) for row in actual],
            [comparable_row(row) for row in expected],
        )
