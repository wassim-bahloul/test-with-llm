
import json
from pathlib import Path

from generator.prompts import SYSTEM, build_prompt
from generator.llm_client import ask

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS_DIR = PROJECT_ROOT / "requirements"
OUTPUT_FILE = PROJECT_ROOT / "testcases" / "generated.json"


def load_stories():
    stories = []

    for file_path in REQUIREMENTS_DIR.glob("*.json"):
        print(f"Reading: {file_path.name}")

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, list):
            stories.extend(data)
        elif isinstance(data, dict):
            stories.append(data)
        else:
            raise ValueError(f"Invalid JSON structure: {file_path.name}")

    return stories


def generate():
    stories = load_stories()
    all_test_cases = []

    print(f"\nFound {len(stories)} user stories.")

    for index, story in enumerate(stories, start=1):
        story_id = story.get("id", f"US-{index:02d}")

        print(f"\nGenerating tests for {story_id}...")

        prompt = SYSTEM + "\n\n" + build_prompt(story)

        try:
            response = ask(prompt)
            test_cases = json.loads(response)

            if not isinstance(test_cases, list):
                raise ValueError("Gemini did not return a JSON array.")

# Assign globally unique IDs
            for case_index, test_case in enumerate(test_cases, start=1):
                test_case["id"] = f"TC-{story_id}-{case_index:03d}"

            all_test_cases.extend(test_cases)
            print(f"Generated {len(test_cases)} test cases.")

        except Exception as error:
            print(f"Error generating {story_id}: {error}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(all_test_cases, file, indent=4, ensure_ascii=False)

    print("\nGeneration finished!")
    print(f"Total test cases: {len(all_test_cases)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    generate()
