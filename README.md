 # Test-with-LLM

 An AI-assisted web test automation project for the SauceDemo storefront. It combines Gemini-generated test cases, JSON-based test case validation, Selenium automation, and pytest reporting with a local browser dashboard for running test suites.

 ## Features

 - Generates test cases from structured user stories using Gemini
 - Validates generated cases against a Pydantic schema and acceptance criteria
 - Separates valid and rejected test cases into JSON files
 - Executes JSON-driven Selenium tests against `https://www.saucedemo.com/`
 - Covers login, product catalog, cart, checkout, navigation, responsive behavior, cross-browser behavior, and basic robustness/performance
 - Runs Chrome, Firefox, or Edge through a shared pytest fixture
 - Provides an interactive local dashboard with suite selection and HTML/XML reports

 ## Project structure

 ```text
 automation/
   engine/          Test case translation, execution, and verification
   pages/           Selenium Page Object classes
   tests/           pytest suites and the JSON test runner
   utils/           Driver factory and test case loader
 generator/
   generate_tests.py  Generate test cases from user stories
   llm_client.py      Gemini API client
   prompts.py         Prompt templates
   schema.py          Pydantic test case schema
   validate.py        Structural and requirement validation
 requirements/      Source user stories and acceptance criteria
 testcases/         Generated and validated test case JSON files
 reports/           Generated HTML and JUnit report output
 dashboard.py       Local test dashboard and suite runner
 conftest.py        pytest CLI options and Selenium fixture
 ```

 ## Requirements

 - Python 3.10 or newer
 - Chrome, Firefox, or Microsoft Edge
 - A Gemini API key
 - Internet access for SauceDemo and Gemini

 ## Installation

 Clone the repository and create a virtual environment:

 ```bash
 git clone https://github.com/wassim-bahloul/test-with-llm.git
 cd test-with-llm

 python -m venv .venv

 # Windows
 .venv\Scripts\activate

 # macOS/Linux
 source .venv/bin/activate

 python -m pip install --upgrade pip
 pip install -r requirements.txt
 ```

 Create a `.env` file in the project root:

 ```dotenv
 GEMINI_API_KEY=your_api_key_here
 ```

 The `.env` file is ignored by Git. Never commit API keys or credentials.

 ## Generate test cases

 1. Update or add user stories in `requirements/*.json`.
 2. Generate test cases with Gemini:

 ```bash
 python generator/generate_tests.py
 ```

 Generated cases are written to `testcases/generated.json`.

 Validate and classify them:

 ```bash
 python generator/validate.py
 ```

 Validation writes:

 - `testcases/automatically_validated.json` for valid cases
 - `testcases/rejected.json` for invalid cases

 The JSON runner loads `testcases/automatically_validated.json`. Add or review manually validated cases as needed before running broader suites.

 ## Run tests

 Run the complete pytest suite in Chrome:

 ```bash
 pytest
 ```

 Select a browser:

 ```bash
 pytest --browser chrome
 pytest --browser firefox
 pytest --browser edge
 ```

 Run a marked suite:

 ```bash
 pytest -m functional
 pytest -m crossbrowser
 pytest -m responsive
 pytest -m performance
 ```

 Run one test file:

 ```bash
 pytest automation/tests/test_json_runner.py --browser chrome
 ```

 Generate an HTML report:

 ```bash
 pytest --html=reports/report.html --self-contained-html
 ```

 Run tests in parallel:

 ```bash
 pytest -n auto
 ```

 ## Local dashboard

 Start the dashboard with:

 ```bash
 python dashboard.py
 ```

 It opens `http://127.0.0.1:8765/` in your browser. From the dashboard you can run all tests or an individual functional, cross-browser, responsive, or performance suite and view live pass/fail counts and logs.

 ## Test suites

 | Marker | Scope |
 | --- | --- |
 | `functional` | JSON-driven end-to-end SauceDemo workflows |
 | `crossbrowser` | Login and cart/checkout workflows across browsers |
 | `responsive` | Login page layout at mobile, tablet, laptop, and desktop sizes |
 | `performance` | Page load time, repeated cart operations, and invalid-login behavior |

 ## Reports

 HTML reports are stored in `reports/`. The dashboard can also produce JUnit XML output for test-result inspection.

 ## Troubleshooting

 - **Browser or driver fails to start:** install or update the selected browser and ensure it is available on `PATH`.
 - **Gemini generation fails:** verify `.env` contains `GEMINI_API_KEY` and that the key has access to the configured model.
 - **No generated cases are executed:** run `python generator/validate.py` and ensure valid cases are present in `testcases/automatically_validated.json`.
 - **SauceDemo is unreachable:** verify internet access and confirm the public demo site is available.
 - **Login or selector errors:** SauceDemo UI identifiers or test data may have changed.

 ## Contributing

 1. Create a focused feature branch.
 2. Add or update user stories, test cases, or Selenium page objects.
 3. Run the relevant pytest suite before submitting changes.
 4. Do not commit `.env`, virtual environments, browser data, or generated reports.

 ## License

 No license is currently declared. Add a `LICENSE` file if you intend to permit reuse, modification, or distribution.
