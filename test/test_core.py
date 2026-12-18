import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.core import (strip_accessible_prefix, summarize, validate_field,
                      validate_fields)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class StripTests(unittest.TestCase):
    def test_colon_separator(self):
        r = strip_accessible_prefix("Email", "Email: a@example.com")
        self.assertTrue(r["stripped"])
        self.assertEqual(r["value"], "a@example.com")

    def test_space_separator(self):
        r = strip_accessible_prefix("Email", "Email a@example.com")
        self.assertEqual(r["value"], "a@example.com")

    def test_dash_separator(self):
        r = strip_accessible_prefix("Email", "Email - a@example.com")
        self.assertEqual(r["value"], "a@example.com")

    def test_pipe_separator(self):
        r = strip_accessible_prefix("Email", "Email | a@example.com")
        self.assertEqual(r["value"], "a@example.com")

    def test_case_different_not_stripped(self):
        r = strip_accessible_prefix("Email", "email: a@example.com")
        self.assertFalse(r["stripped"])

    def test_partial_prefix_not_stripped(self):
        r = strip_accessible_prefix("Email address", "Email: a@example.com")
        self.assertFalse(r["stripped"])

    def test_glued_prefix_not_stripped(self):
        r = strip_accessible_prefix("Email", "Emaila@example.com")
        self.assertFalse(r["stripped"])

    def test_value_equal_name_strips_to_empty(self):
        r = strip_accessible_prefix("Email", "Email")
        self.assertTrue(r["stripped"])
        self.assertEqual(r["value"], "")

    def test_data_starting_with_dash_preserved(self):
        r = strip_accessible_prefix("Code", "Code: -42")
        self.assertEqual(r["value"], "-42")

    def test_empty_name_no_strip(self):
        self.assertFalse(strip_accessible_prefix("", "x")["stripped"])


class ValidateTests(unittest.TestCase):
    def test_exact_match(self):
        self.assertEqual(
            validate_field("Email", "a@example.com", "a@example.com")["verdict"],
            "exact_match")

    def test_stripped_exact_match(self):
        self.assertEqual(
            validate_field("Email", "Email: a@example.com",
                           "a@example.com")["verdict"],
            "stripped_exact_match")

    def test_mismatch(self):
        self.assertEqual(
            validate_field("Email", "Email: b@example.com",
                           "a@example.com")["verdict"], "mismatch")

    def test_empty_after_strip(self):
        self.assertEqual(validate_field("Email", "Email:", "a@example.com")
                         ["verdict"], "empty_after_strip")

    def test_missing_expected_fails_closed(self):
        self.assertEqual(validate_field("Email", "a@example.com", "")
                         ["verdict"], "missing_expected")

    def test_fields_all_exact(self):
        r = validate_fields([
            {"name": "Email", "value": "Email: a@example.com",
             "expected": "a@example.com"},
            {"name": "City", "value": "Exampletown", "expected": "Exampletown"}])
        self.assertEqual(r["verdict"], "all_exact")
        self.assertEqual(r["matched"], 2)

    def test_fields_one_mismatch_fails_all(self):
        r = validate_fields([
            {"name": "Email", "value": "a@example.com",
             "expected": "a@example.com"},
            {"name": "City", "value": "Elsewhere", "expected": "Exampletown"}])
        self.assertEqual(r["verdict"], "has_mismatch")
        self.assertEqual(r["failed"], 1)

    def test_fields_empty_inconclusive(self):
        self.assertEqual(validate_fields([])["verdict"], "inconclusive")

    def test_summarize(self):
        self.assertIn("matched=1/1", summarize(validate_fields(
            [{"name": "A", "value": "x", "expected": "x"}])))


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, os.path.join(ROOT, "src/cli.py"),
                               *args], capture_output=True, text=True)

    def test_cli_single_ok(self):
        p = self.run_cli("--name", "Email", "--value", "Email: a@example.com",
                         "--expected", "a@example.com", "--json")
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["verdict"], "stripped_exact_match")

    def test_cli_single_mismatch(self):
        p = self.run_cli("--name", "Email", "--value", "b@example.com",
                         "--expected", "a@example.com")
        self.assertEqual(p.returncode, 1)

    def test_cli_missing_expected(self):
        p = self.run_cli("--name", "Email", "--value", "a@example.com")
        self.assertEqual(p.returncode, 2)

    def test_cli_input_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                         delete=False) as fh:
            json.dump([{"name": "Email", "value": "a@example.com",
                        "expected": "a@example.com"}], fh)
            path = fh.name
        try:
            p = self.run_cli("--input", path, "--json")
            self.assertEqual(p.returncode, 0)
            self.assertEqual(json.loads(p.stdout)["verdict"], "all_exact")
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
