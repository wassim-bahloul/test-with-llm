
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

TEST_CASES_FILE = (
    PROJECT_ROOT / "testcases" / "automatically_validated.json"
)


def load_test_cases():
    with open(TEST_CASES_FILE, "r", encoding="utf-8") as file:
        test_cases = json.load(file)

    if not isinstance(test_cases, list):
        raise ValueError("Expected a JSON list of test cases.")

    return test_cases


def get_automatable_cases():
    return [
        case for case in load_test_cases()
        if case.get("automation_status") == "ready"
    ]


def get_test_case_by_id(test_id):
    for case in load_test_cases():
        if case.get("id") == test_id:
            return case

    raise ValueError(f"Test case not found: {test_id}")
