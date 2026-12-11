import csv
import runpy
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch


class MainInputErrorsTest(unittest.TestCase):
    def test_input_error_saves_summary_and_skips_assignment_checks(self):
        project_dir = Path(__file__).resolve().parents[1]
        main_path = project_dir / "main.py"
        data_dir = project_dir / "data/fixtures/small"

        def read_csv(path):
            with open(path, encoding="utf-8", newline="") as file:
                return list(csv.DictReader(file))

        reader_data = {
            "read_nurses": read_csv(data_dir / "nurses.csv"),
            "read_schedule": read_csv(data_dir / "base/schedule.csv"),
            "read_requirements": read_csv(data_dir / "requirements.csv"),
            "read_unavailability": read_csv(data_dir / "unavailability.csv"),
        }

        for reader_name in reader_data:
            with self.subTest(reader=reader_name):
                expected_message = f"입력 오류 테스트: {reader_name}"

                with (
                    patch(
                        "csv_readers.read_nurses",
                        return_value=reader_data["read_nurses"],
                    ) as nurses_reader,
                    patch(
                        "csv_readers.read_schedule",
                        return_value=reader_data["read_schedule"],
                    ) as schedule_reader,
                    patch(
                        "csv_readers.read_requirements",
                        return_value=reader_data["read_requirements"],
                    ) as requirements_reader,
                    patch(
                        "csv_readers.read_unavailability",
                        return_value=reader_data["read_unavailability"],
                    ) as unavailability_reader,
                    patch(
                        "assignment_checks.check_unavailable_assignments"
                    ) as unavailable_check,
                    patch(
                        "assignment_checks.check_min_staff"
                    ) as min_staff_check,
                    patch(
                        "assignment_checks.check_max_consecutive_work_days"
                    ) as consecutive_check,
                    patch(
                        "assignment_checks.check_forbidden_transitions"
                    ) as transition_check,
                    patch(
                        "result_writer.save_assignment_issues"
                    ) as save_result,
                    patch(
                        "result_writer.save_validation_summary"
                    ) as save_summary,
                    redirect_stdout(StringIO()),
                ):
                    reader_mocks = {
                        "read_nurses": nurses_reader,
                        "read_schedule": schedule_reader,
                        "read_requirements": requirements_reader,
                        "read_unavailability": unavailability_reader,
                    }
                    failing_reader = reader_mocks[reader_name]
                    failing_reader.side_effect = ValueError(expected_message)

                    with self.assertRaises(ValueError) as caught:
                        runpy.run_path(
                            str(main_path),
                            run_name="__main__",
                        )

                    self.assertEqual(
                        str(caught.exception),
                        expected_message,
                    )
                    failing_reader.assert_called_once()
                    unavailable_check.assert_not_called()
                    min_staff_check.assert_not_called()
                    consecutive_check.assert_not_called()
                    transition_check.assert_not_called()
                    save_result.assert_not_called()
                    save_summary.assert_called_once()
                    summary = save_summary.call_args.args[1]

                    self.assertEqual(summary["input_status"], "INVALID")
                    self.assertEqual(summary["input_issue_count"], 1)
                    self.assertEqual(summary["assignment_status"], "NOT_RUN")
                    self.assertIsNone(summary["assignment_issue_count"])
                    self.assertEqual(summary["input_error"], expected_message)
