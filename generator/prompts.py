
import json

SYSTEM = """
You are a senior QA engineer specialized in software testing
and ISTQB black-box testing techniques.

Your task is to generate accurate, diverse and executable
test cases from software requirements.

Do not invent requirements, business rules, field limits,
or expected application behavior.
"""


def build_prompt(story):

    story_data = json.dumps(
        story,
        ensure_ascii=False,
        indent=2
    )

    feature = story.get("feature", "TEST")
    prefix = feature.upper().replace(" ", "")[:5]

    return f"""
Analyze the following software requirement and generate
black-box test cases.

REQUIREMENT:
{story_data}

TESTING REQUIREMENTS:

1. Generate positive scenarios using valid data.
2. Generate negative scenarios using invalid data
   or forbidden behavior.
3. Apply equivalence partitioning when appropriate.
4. Apply boundary value analysis when explicit field
   limits exist.
5. Apply decision table testing for combinations
   of business conditions.
6. Apply state transition testing when the feature
   involves different states.
7. Cover EVERY acceptance criterion with at least
   one test case.
8. Generate between 8 and 12 distinct test cases.
9. Avoid duplicate or redundant test cases.
10. Do not invent expected behavior that is not
    supported by the requirement.

OUTPUT FORMAT:

Return ONLY a valid JSON array.
Do not include explanations, Markdown or code fences.

Every test case MUST contain exactly these 10 fields:

{{
    "id": "TEMP-ID",
    "user_story": "{story.get('id', 'US-XX')}",
    "objective": "Description of what is being tested",
    "preconditions": "Conditions before execution",
    "test_data": {{}},
    "steps": ["Step 1", "Step 2"],
    "expected_result": "Expected application behavior",
    "type": "positive",
    "technique": "equivalence partitioning",
    "acceptance_criterion": "AC1"
}}

RULES:

- IDs must be unique and sequential within this story.
- The user_story field must contain the story ID.
- The acceptance_criterion field must contain
  an actual acceptance criterion ID from the input.
- The type field must be either "positive" or "negative".
- The test_data field must be a JSON object.
- The steps field must be a JSON array of strings.
- Use only the ten specified fields.
- Return between 8 and 12 test cases.
"""
