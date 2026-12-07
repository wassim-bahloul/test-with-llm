import json
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import webbrowser
import xml.etree.ElementTree as ET
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8765
SUITES = {
    "all": None,
    "functional": "functional",
    "crossbrowser": "crossbrowser",
    "responsive": "responsive",
    "performance": "performance",
}

_lock = threading.Lock()
_state = {
    "run_id": None,
    "status": "idle",
    "suite": None,
    "started_at": None,
    "finished_at": None,
    "duration": 0,
    "exit_code": None,
    "counts": {"passed": 0, "failed": 0, "skipped": 0, "total": 0},
    "tests": [],
    "logs": [],
    "error": None,
}


PAGE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#10131b">
  <title>Test dashboard</title>
  <style>
    :root {
      color-scheme: dark;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: #10131b;
      color: #eef0f6;
      font-synthesis: none;
      text-rendering: optimizeLegibility;
      --panel: #181c27;
      --border: #2a3040;
      --muted: #9299ac;
      --green: #64d9a1;
      --red: #ff7785;
      --yellow: #f5c66b;
      --purple: #a99bff;
    }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; }
    button { font: inherit; }
    .shell { max-width: 1440px; margin: 0 auto; padding: 38px 42px 54px; }
    header { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; margin-bottom: 30px; }
    .eyebrow { color: var(--purple); font: 700 11px/1.3 ui-monospace, SFMono-Regular, Consolas, monospace; letter-spacing: .14em; text-transform: uppercase; }
    h1 { margin: 8px 0 7px; font-size: clamp(28px, 4vw, 40px); letter-spacing: -.045em; }
    .subtitle { color: var(--muted); margin: 0; font-size: 14px; }
    .connection { color: var(--muted); display: flex; align-items: center; gap: 9px; font: 12px ui-monospace, SFMono-Regular, Consolas, monospace; padding-top: 8px; }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--green); box-shadow: 0 0 12px #64d9a155; }
    .controls { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 20px; }
    .controls-label { color: var(--muted); font-size: 12px; margin-right: 4px; }
    .suite-button { border: 1px solid var(--border); color: #c7ccda; background: #171b25; border-radius: 9px; padding: 10px 14px; cursor: pointer; transition: .15s ease; font-size: 13px; }
    .suite-button:hover { border-color: #555d73; color: white; }
    .suite-button:disabled { opacity: .48; cursor: not-allowed; }
    .suite-button.primary { background: #8d7cff; border-color: #8d7cff; color: white; font-weight: 700; margin-left: auto; padding-left: 19px; padding-right: 19px; }
    .suite-button.primary:hover { background: #a093ff; }
    .suite-button.primary:disabled { background: #5a527c; border-color: #5a527c; }
    .status-line { height: 22px; color: var(--muted); font-size: 12px; margin-bottom: 12px; }
    .cards { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-bottom: 20px; }
    .card, .panel { background: var(--panel); border: 1px solid var(--border); border-radius: 13px; }
    .card { padding: 19px 20px; min-height: 105px; }
    .card-label { color: var(--muted); font-size: 12px; }
    .card-value { margin-top: 9px; font: 700 28px/1 ui-monospace, SFMono-Regular, Consolas, monospace; letter-spacing: -.04em; }
    .card-value.green { color: var(--green); }
    .card-value.red { color: var(--red); }
    .card-value.yellow { color: var(--yellow); }
    .content { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(330px, .9fr); gap: 16px; }
    .panel { min-width: 0; overflow: hidden; }
    .panel-head { display: flex; justify-content: space-between; align-items: center; padding: 17px 19px; border-bottom: 1px solid var(--border); }
    h2 { font-size: 14px; margin: 0; letter-spacing: -.01em; }
    .panel-meta { color: var(--muted); font: 11px ui-monospace, SFMono-Regular, Consolas, monospace; }
    .results { min-height: 300px; max-height: 520px; overflow: auto; }
    .empty { color: var(--muted); font-size: 13px; padding: 28px 20px; line-height: 1.6; }
    .test-row { padding: 13px 19px; border-bottom: 1px solid #252a37; }
    .test-row:last-child { border-bottom: 0; }
    .test-title { display: flex; align-items: flex-start; gap: 9px; font: 12px/1.5 ui-monospace, SFMono-Regular, Consolas, monospace; overflow-wrap: anywhere; }
    .test-state { flex: 0 0 auto; width: 7px; height: 7px; margin-top: 5px; border-radius: 50%; background: var(--muted); }
    .test-state.passed { background: var(--green); }
    .test-state.failed { background: var(--red); }
    .test-state.skipped { background: var(--yellow); }
    .test-detail { white-space: pre-wrap; overflow-wrap: anywhere; margin: 8px 0 0 16px; color: #ffabb3; font: 11px/1.55 ui-monospace, SFMono-Regular, Consolas, monospace; }
    .log { min-height: 300px; max-height: 520px; overflow: auto; padding: 14px 17px; color: #aeb5c6; background: #12151d; white-space: pre-wrap; overflow-wrap: anywhere; font: 11px/1.65 ui-monospace, SFMono-Regular, Consolas, monospace; }
    .run-info { color: var(--muted); font-size: 11px; }
    @media (max-width: 800px) {
      .shell { padding: 28px 18px 40px; }
      .content { grid-template-columns: 1fr; }
      .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      header { flex-direction: column; }
      .suite-button.primary { margin-left: 0; }
    }
    @media (max-width: 460px) {
      .controls { align-items: stretch; }
      .controls-label { width: 100%; }
      .suite-button { flex: 1 1 42%; }
      .suite-button.primary { flex: 1 1 100%; }
      .card { padding: 15px; }
    }
  </style>
</head>
<body>
  <main class="shell">
    <header>
      <div>
        <div class="eyebrow">Quality / Test runner</div>
        <h1>Test dashboard</h1>
        <p class="subtitle">Run a suite and inspect its results as they arrive.</p>
      </div>
      <div class="connection"><span class="dot"></span>LOCAL RUNNER</div>
    </header>
    <section class="controls" aria-label="Test suite controls">
      <span class="controls-label">Choose a suite</span>
      <button class="suite-button" data-suite="functional">Functional</button>
      <button class="suite-button" data-suite="crossbrowser">Cross-browser</button>
      <button class="suite-button" data-suite="responsive">Responsive</button>
      <button class="suite-button" data-suite="performance">Performance</button>
      <button class="suite-button primary" id="run-all">Run all tests</button>
    </section>
    <div class="status-line" id="status-line" role="status">Ready to run tests.</div>
    <section class="cards" aria-label="Run summary">
      <article class="card"><div class="card-label">Tests</div><div class="card-value" id="total">—</div></article>
      <article class="card"><div class="card-label">Passed</div><div class="card-value green" id="passed">—</div></article>
      <article class="card"><div class="card-label">Failed</div><div class="card-value red" id="failed">—</div></article>
      <article class="card"><div class="card-label">Duration</div><div class="card-value yellow" id="duration">—</div></article>
    </section>
    <section class="content">
      <article class="panel">
        <div class="panel-head"><h2>Test results</h2><span class="panel-meta" id="result-meta">NO RUNS YET</span></div>
        <div class="results" id="results"><div class="empty">Choose a suite above to start. Individual tests and failure details will appear here when the run finishes.</div></div>
      </article>
      <article class="panel">
        <div class="panel-head"><h2>Run output</h2><span class="panel-meta" id="log-meta">LIVE</span></div>
        <pre class="log" id="logs">Waiting for a test run...</pre>
      </article>
    </section>
  </main>
  <script>
    const suiteButtons = [...document.querySelectorAll("[data-suite]")];
    const runAll = document.getElementById("run-all");
    const statusLine = document.getElementById("status-line");
    let activeRun = false;
    let lastRunId = null;
    let lastLogCount = 0;

    function formatDuration(seconds) {
      if (seconds < 1) return `${Math.round(seconds * 1000)} ms`;
      return `${seconds.toFixed(2)} s`;
    }

    function setBusy(busy) {
      activeRun = busy;
      [...suiteButtons, runAll].forEach(button => { button.disabled = busy; });
      runAll.textContent = busy ? "Running…" : "Run all tests";
    }

    function showResults(tests) {
      const container = document.getElementById("results");
      container.replaceChildren();
      if (!tests.length) {
        const empty = document.createElement("div");
        empty.className = "empty";
        empty.textContent = "No test cases were reported for this run.";
        container.append(empty);
        return;
      }
      tests.forEach(test => {
        const row = document.createElement("div");
        row.className = "test-row";
        const title = document.createElement("div");
        title.className = "test-title";
        const dot = document.createElement("span");
        dot.className = `test-state ${test.status}`;
        const name = document.createElement("span");
        name.textContent = `${test.name} · ${formatDuration(test.duration)}`;
        title.append(dot, name);
        row.append(title);
        if (test.detail) {
          const detail = document.createElement("pre");
          detail.className = "test-detail";
          detail.textContent = test.detail;
          row.append(detail);
        }
        container.append(row);
      });
    }

    function update(data) {
      if (data.run_id && data.run_id !== lastRunId) {
        lastRunId = data.run_id;
        lastLogCount = 0;
      }
      const counts = data.counts;
      document.getElementById("total").textContent = counts.total || "0";
      document.getElementById("passed").textContent = counts.passed || "0";
      document.getElementById("failed").textContent = counts.failed || "0";
      document.getElementById("duration").textContent = data.status === "running"
        ? formatDuration(data.duration)
        : (data.started_at ? formatDuration(data.duration) : "—");
      document.getElementById("result-meta").textContent = data.suite
        ? `${data.suite.toUpperCase()} · ${data.status.toUpperCase()}`
        : "NO RUNS YET";
      document.getElementById("log-meta").textContent = data.status === "running" ? "RUNNING" : "LIVE";
      if (data.started_at) {
        const start = new Date(data.started_at).toLocaleTimeString();
        statusLine.textContent = data.status === "running"
          ? `Running ${data.suite} suite · started ${start}`
          : `Last run ${data.status} · ${start}${data.finished_at ? ` · finished ${new Date(data.finished_at).toLocaleTimeString()}` : ""}`;
      } else {
        statusLine.textContent = "Ready to run tests.";
      }
      if (data.error) statusLine.textContent = `Runner error: ${data.error}`;
      if (data.tests.length || data.status !== "idle") showResults(data.tests);
      const logBox = document.getElementById("logs");
      if (data.logs.length !== lastLogCount || data.error) {
        logBox.textContent = data.logs.join("") || (data.error ? data.error : "Waiting for test output...");
        logBox.scrollTop = logBox.scrollHeight;
        lastLogCount = data.logs.length;
      }
      setBusy(data.status === "running");
    }

    async function refresh() {
      try {
        const response = await fetch("/api/status", { cache: "no-store" });
        if (!response.ok) throw new Error(`Status request failed (${response.status})`);
        update(await response.json());
      } catch (error) {
        statusLine.textContent = `Dashboard connection error: ${error.message}`;
      }
    }

    async function startRun(suite) {
      if (activeRun) return;
      try {
        const response = await fetch("/api/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ suite })
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || `Run request failed (${response.status})`);
        update(data);
      } catch (error) {
        statusLine.textContent = `Could not start tests: ${error.message}`;
      }
    }

    suiteButtons.forEach(button => button.addEventListener("click", () => startRun(button.dataset.suite)));
    runAll.addEventListener("click", () => startRun("all"));
    refresh();
    window.setInterval(refresh, 1000);
  </script>
</body>
</html>
"""


def _read_results(report_path):
    root = ET.parse(report_path).getroot()
    tests = []
    for case in root.iter("testcase"):
        failure = case.find("failure")
        error = case.find("error")
        skipped = case.find("skipped")
        issue = failure if failure is not None else error
        status = "failed" if issue is not None else "skipped" if skipped is not None else "passed"
        detail = ""
        if issue is not None:
            detail = issue.get("message", "") + ("\n" if issue.get("message") else "") + (issue.text or "")
        elif skipped is not None:
            detail = skipped.get("message", "") or (skipped.text or "")
        tests.append({
            "name": f"{case.get('classname', '')}::{case.get('name', '')}".strip(":"),
            "status": status,
            "duration": float(case.get("time", 0)),
            "detail": detail.strip(),
        })
    counts = {
        "passed": sum(test["status"] == "passed" for test in tests),
        "failed": sum(test["status"] == "failed" for test in tests),
        "skipped": sum(test["status"] == "skipped" for test in tests),
        "total": len(tests),
    }
    return tests, counts


def _run_tests(suite, run_id):
    started = time.monotonic()
    report_dir = tempfile.TemporaryDirectory(prefix="pytest-dashboard-")
    report_path = Path(report_dir.name) / "results.xml"
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-s",
        "--tb=short",
        "--color=no",
        "--browser=edge",
        f"--junitxml={report_path}",
    ]
    marker = SUITES[suite]
    if marker:
        command.extend(["-m", marker])

    try:
        process = subprocess.Popen(
            command,
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        with _lock:
            if _state["run_id"] != run_id:
                return
            _state["process_id"] = process.pid
        for line in process.stdout:
            with _lock:
                if _state["run_id"] == run_id:
                    _state["logs"].append(line)
                    _state["logs"] = _state["logs"][-300:]
        exit_code = process.wait()
        tests, counts = _read_results(report_path) if report_path.exists() else ([], {"passed": 0, "failed": 0, "skipped": 0, "total": 0})
        elapsed = time.monotonic() - started
        with _lock:
            if _state["run_id"] == run_id:
                _state.update({
                    "status": "passed" if exit_code == 0 else "failed",
                    "finished_at": datetime.now().astimezone().isoformat(),
                    "duration": elapsed,
                    "exit_code": exit_code,
                    "counts": counts,
                    "tests": tests,
                    "process_id": None,
                })
    except Exception as exc:
        with _lock:
            if _state["run_id"] == run_id:
                _state.update({
                    "status": "failed",
                    "finished_at": datetime.now().astimezone().isoformat(),
                    "duration": time.monotonic() - started,
                    "error": str(exc),
                    "process_id": None,
                })
    finally:
        report_dir.cleanup()


def _snapshot():
    with _lock:
        state = dict(_state)
        state["counts"] = dict(_state["counts"])
        state["tests"] = list(_state["tests"])
        state["logs"] = list(_state["logs"])
        if state["status"] == "running" and state["started_at"]:
            started = datetime.fromisoformat(state["started_at"]).timestamp()
            state["duration"] = max(0, time.time() - started)
        state.pop("process_id", None)
        return state


class DashboardHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/status":
            self._send_json(200, _snapshot())
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/run":
            self._send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1024:
                raise ValueError("Request body must be between 1 and 1024 bytes")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
            suite = payload.get("suite")
            if not isinstance(suite, str) or suite not in SUITES:
                self._send_json(400, {"error": "Choose a valid test suite"})
                return
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": str(exc)})
            return

        with _lock:
            if _state["status"] == "running":
                self._send_json(409, {"error": "A test run is already in progress"})
                return
            run_id = str(uuid.uuid4())
            _state.update({
                "run_id": run_id,
                "status": "running",
                "suite": suite,
                "started_at": datetime.now().astimezone().isoformat(),
                "finished_at": None,
                "duration": 0,
                "exit_code": None,
                "counts": {"passed": 0, "failed": 0, "skipped": 0, "total": 0},
                "tests": [],
                "logs": [],
                "error": None,
                "process_id": None,
            })
        threading.Thread(target=_run_tests, args=(suite, run_id), daemon=True).start()
        self._send_json(202, _snapshot())

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), DashboardHandler)
    address = f"http://{HOST}:{PORT}/"
    print(f"Test dashboard running at {address}")
    threading.Timer(0.5, webbrowser.open, args=(address,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping test dashboard.")
    finally:
        server.server_close()
