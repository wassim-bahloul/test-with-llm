# StoryTest AI

**From user stories to running browser tests, with an LLM in the loop.**

StoryTest AI turns plain user stories into executable end-to-end tests for the [SauceDemo](https://www.saucedemo.com/) storefront. Google Gemini drafts the test cases, a validator checks them against a schema and the stories' acceptance criteria, and Selenium runs the approved ones in a real browser. A local dashboard lets you launch suites and watch results live.

```mermaid
flowchart LR
    A[User stories<br/>requirements/*.json] --> B[Gemini<br/>generate_tests.py]
    B --> C[generated.json]
    C --> D[Validator<br/>validate.py]
    D -->|valid| E[automatically_validated.json]
    D -->|invalid| F[rejected.json]
    E --> G[Selenium + pytest]
    G --> H[HTML / JUnit reports<br/>and dashboard]
```

## Highlights

- **LLM test design:** Gemini writes positive and negative test cases for each acceptance criterion, naming the test technique it used.
- **Validation:** every generated case is checked for schema, unique ID, a known user story and acceptance criterion, and non-empty steps before it can run.
- **JSON-driven execution:** a translator maps each case's natural-language steps to Selenium page-object actions, and a verifier checks the expected result.
- **Four test suites:** functional, cross-browser, responsive and performance/robustness.
- **Three browsers:** Chrome, Firefox and Edge through one pytest option.
- **Live dashboard:** run any suite from your browser and follow pass/fail counts and logs as they happen.

## Covered user stories

| ID | Story |
| --- | --- |
| US-01 | Login |
| US-02 | Product catalog |
| US-03 | Product details |
| US-04 | Shopping cart |
| US-05 | Checkout information |
| US-06 | Order completion |
| US-07 | Navigation and session |

## Project structure

```text
automation/
  engine/           translator.py, executor.py, verifier.py: turn JSON cases into browser actions and checks
  pages/            Selenium page objects (login, inventory, product, cart, checkout)
  tests/            pytest suites, including the JSON test runner
  utils/            Browser driver factory and test case loader
generator/
  generate_tests.py Generate test cases from user stories with Gemini
  llm_client.py     Gemini API client
  prompts.py        Prompt templates
  schema.py         Pydantic test case schema
  validate.py       Schema and requirement validation
requirements/       User stories and acceptance criteria (JSON)
testcases/          Generated, validated and rejected test cases (JSON)
dashboard.py        Local test dashboard
conftest.py         pytest --browser option and Selenium driver fixture
pytest.ini          Suite markers
```

## Getting started

### Prerequisites

- Python 3.10 or newer
- Chrome, Firefox or Microsoft Edge
- Internet access (SauceDemo and the Gemini API)
- A [Gemini API key](https://aistudio.google.com/apikey), needed only to generate new test cases

### Install

```bash
git clone https://github.com/wassim-bahloul/test-with-llm.git
cd test-with-llm

python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

To generate test cases, create a `.env` file in the project root:

```dotenv
GEMINI_API_KEY=your_api_key_here
```

`.env` is ignored by Git. Never commit API keys.

## Usage

### 1. Generate test cases

Edit or add user stories in `requirements/`, then run from the project root:

```bash
python -m generator.generate_tests
```

The cases are written to `testcases/generated.json`.

### 2. Validate them

```bash
python -m generator.validate
```

Valid cases go to `testcases/automatically_validated.json` and invalid ones to `testcases/rejected.json`, each with the reasons it failed. Review the results before running broader suites.

> Run both commands with `python -m` from the project root. Running the files directly (`python generator/validate.py`) fails, because the scripts import from the `generator` package.

### 3. Run the tests

```bash
pytest                                   # everything, in Chrome
pytest --browser firefox                 # pick a browser: chrome, firefox, edge
pytest -m functional                     # one suite (see the table below)
pytest automation/tests/test_json_runner.py
pytest -n auto                           # in parallel
pytest --html=reports/report.html --self-contained-html
```

### 4. Or use the dashboard

```bash
python dashboard.py
```

It opens <http://127.0.0.1:8765/>, where you can run all tests or a single suite and follow pass/fail counts and logs live.

![Dashboard after a passing Responsive run](docs/screenshots/dashboard-results.png)

<details>
<summary>On a phone-sized screen</summary>

<img src="docs/screenshots/dashboard-mobile.png" alt="Dashboard on a phone-sized screen" width="320">

</details>

## Test suites

| Marker | What it covers |
| --- | --- |
| `functional` | JSON-driven end-to-end SauceDemo workflows |
| `crossbrowser` | Login and cart/checkout flows across browsers |
| `responsive` | Login page layout at mobile, tablet, laptop and desktop sizes |
| `performance` | Page load time, repeated cart operations and invalid-login handling |

## Test case format

Each generated case follows the schema in `generator/schema.py`. A real case from `testcases/automatically_validated.json`:

```json
{
  "id": "TC-US-01-001",
  "user_story": "US-01",
  "objective": "Verify successful login when entering valid credentials",
  "preconditions": "The application is accessible and the user is on the login page.",
  "test_data": { "username": "standard_user", "password": "secret_sauce" },
  "steps": [
    "Enter valid username 'standard_user' into the username field.",
    "Enter valid password into the password field.",
    "Click the Login button."
  ],
  "expected_result": "User is successfully authenticated and redirected to the products page.",
  "type": "positive",
  "technique": "equivalence partitioning",
  "acceptance_criterion": "AC-01"
}
```

## Tech stack

Python · Google Gemini (`google-genai`) · Pydantic · Selenium · pytest (pytest-html, pytest-xdist)

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Browser or driver won't start | Install or update the chosen browser |
| `GEMINI_API_KEY is missing` | Add the key to `.env` in the project root |
| `ModuleNotFoundError: generator` | Run the generator with `python -m` from the project root |
| No functional tests run | Run `python -m generator.validate` and check `testcases/automatically_validated.json` |
| Selector or login errors | SauceDemo's page or test accounts may have changed. Update `automation/pages/` |

## Contributing

1. Create a feature branch.
2. Add or update user stories, test cases or page objects.
3. Run the relevant pytest suite.
4. Open a pull request.

Don't commit `.env`, virtual environments, browser data or generated reports.

## License

No license is declared yet. Add a `LICENSE` file to allow reuse, modification or distribution.
