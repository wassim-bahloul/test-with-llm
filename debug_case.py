
from automation.utils.data_loader import get_test_case_by_id
from automation.engine.translator import translate_test_case

case = get_test_case_by_id("TC-US-01-001")

print("\n========== ORIGINAL JSON STEPS ==========")

for i, step in enumerate(case.get("steps", []), 1):
    print(f"{i}. {step}")

print("\n========== TRANSLATED ACTIONS ==========")

plan = translate_test_case(case)

for i, action in enumerate(plan["actions"], 1):
    print(f"{i}. {action}")
