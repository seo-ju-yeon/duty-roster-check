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
    def test_forbidden_transition_result_csv(self):
        project_dir = Path(__file__).resolve().parents[1]
        data_dir = project_dir / "data/fixtures/small"

        def read_csv(path):
            with open(path, encoding="utf-8", newline="") as file:
                return list(csv.DictReader(file))

        with open(project_dir / "config.toml", mode="rb") as file:
            config = tomllib.load(file)

        schedule = read_csv(data_dir / "cases/forbidden_transition.csv")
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

        with tempfile.TemporaryDirectory() as temporary_dir:
            output_path = Path(temporary_dir) / "assignment_issues.csv"
            save_assignment_issues(
                output_path,
                issues,
                Path("data/fixtures/small/cases/forbidden_transition.csv"),
            )
            actual = read_csv(output_path)

        expected = [
            row
            for row in read_csv(data_dir / "expected_issues.csv")
            if row["case_id"] == "forbidden_transition"
            and row["category"] == "assignment"
        ]

        for row in expected:
            row["file"] = str(Path("data/fixtures/small") / row["file"])

        columns = [
            "rule_id", "file", "nurse_id", "date", "end_date",
            "shift", "actual", "expected", "reason",
        ]

        def comparable_row(row):
            result = {column: row[column] for column in columns}
            result["reason"] = result["reason"].removesuffix(".")
            return result

        self.assertEqual(len(actual), 2)
        self.assertCountEqual(
            [comparable_row(row) for row in actual],
            [comparable_row(row) for row in expected],
        )
