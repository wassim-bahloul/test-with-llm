
import json
from pathlib import Path

from pydantic import ValidationError
from generator.schema import TestCase

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REQUIREMENTS_DIR = PROJECT_ROOT / "requirements"
INPUT_FILE = PROJECT_ROOT / "testcases" / "generated.json"

VALID_FILE = PROJECT_ROOT / "testcases" / "automatically_validated.json"
REJECTED_FILE = PROJECT_ROOT / "testcases" / "rejected.json"


def load_requirements():
    """Load all user stories and their acceptance criteria."""

    requirements = {}

    for file_path in REQUIREMENTS_DIR.glob("*.json"):
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        stories = data if isinstance(data, list) else [data]

        for story in stories:
            story_id = story["id"]

            requirements[story_id] = {
                criterion["id"]
                for criterion in story.get("acceptance_criteria", [])
            }

    return requirements


def validate_cases():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        test_cases = json.load(file)

    requirements = load_requirements()

    valid_cases = []
    rejected_cases = []
    seen_ids = set()

    for index, case in enumerate(test_cases, start=1):

        errors = []

        # 1. Check structure using Pydantic
        try:
            validated_case = TestCase.model_validate(case)
            case = validated_case.model_dump()

        except ValidationError as error:
            errors.append(f"Schema error: {error}")

        # 2. Check unique test case IDs
        case_id = case.get("id")

        if case_id in seen_ids:
            errors.append(f"Duplicate test case ID: {case_id}")
        else:
            seen_ids.add(case_id)

        # 3. Check whether the user story exists
        story_id = case.get("user_story")

        if story_id not in requirements:
            errors.append(f"Unknown user story: {story_id}")

        else:
            # 4. Check whether the acceptance criterion exists
            criterion_id = case.get("acceptance_criterion")

            if criterion_id not in requirements[story_id]:
                errors.append(
                    f"Unknown acceptance criterion: "
                    f"{criterion_id} for {story_id}"
                )

        # 5. Check meaningful text fields
        for field in ["objective", "expected_result"]:
            value = case.get(field)

            if not isinstance(value, str) or not value.strip():
                errors.append(f"Empty or invalid field: {field}")

        steps = case.get("steps")

        if not isinstance(steps, list) or not steps:
            errors.append("Steps must not be empty.")
        elif any(
            not isinstance(step, str) or not step.strip()
            for step in steps
        ):
            errors.append("Steps contain empty or invalid entries.")

        # 6. Classify the test case
        if errors:
            rejected_cases.append({
                "case": case,
                "errors": errors
            })
            print(f"TC #{index}: INVALID")
            for error in errors:
                print(f"   - {error}")

        else:
            valid_cases.append(case)
            print(f"TC #{index}: VALID")

    # Save results
    with open(VALID_FILE, "w", encoding="utf-8") as file:
        json.dump(valid_cases, file, indent=4, ensure_ascii=False)

    with open(REJECTED_FILE, "w", encoding="utf-8") as file:
        json.dump(rejected_cases, file, indent=4, ensure_ascii=False)

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Total cases: {len(test_cases)}")
    print(f"Valid cases: {len(valid_cases)}")
    print(f"Invalid cases: {len(rejected_cases)}")


if __name__ == "__main__":
    validate_cases()
