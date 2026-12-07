from typing import Any, Literal
from pydantic import BaseModel, Field


class TestCase(BaseModel):
    id: str
    user_story: str
    objective: str
    preconditions: str
    test_data: dict[str, Any]
    steps: list[str]
    expected_result: str
    type: Literal["positive", "negative"]
    technique: str
    acceptance_criterion: str