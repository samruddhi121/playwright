import argparse
import csv
import html
import re
import statistics
import sys
from collections import Counter
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path


REPORTS_DIR = Path("reports")


def _read_junit(path: Path) -> list[dict]:
    root = ET.parse(path).getroot()
    cases = []

    for element in root.iter("testcase"):
        failure = element.find("failure")
        error = element.find("error")
        skipped = element.find("skipped")
        problem = failure if failure is not None else error

        if problem is not None:
            status = "FAILED"
            details = problem.get("message", "") + "\n" + (problem.text or "")
        elif skipped is not None:
            status = "SKIPPED"
            details = skipped.get("message", "") + "\n" + (skipped.text or "")
        else:
            status = "PASSED"
            details = ""

        classname = element.get("classname", "")
        name = element.get("name", "Unnamed test")
        cases.append({
            "name": f"{classname}::{name}" if classname else name,
            "status": status,
            "duration": float(element.get("time", 0) or 0),
            "details": details.strip(),
        })

    return cases


def _read_playwright_html(path: Path) -> list[dict]:
    content = path.read_text(encoding="utf-8")
    cases = []

    for row in re.findall(r"<tr>(.*?)</tr>", content, flags=re.IGNORECASE | re.DOTALL):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.IGNORECASE | re.DOTALL)
        if len(cells) < 3 or "test-name" not in cells[0]:
            continue

        name_match = re.search(
            r'<div class="test-name">(.*?)</div>',
            cells[0],
            flags=re.IGNORECASE | re.DOTALL,
        )
        status_match = re.search(
            r'<span class="badge [^"]+">\s*(.*?)\s*</span>',
            cells[1],
            flags=re.IGNORECASE | re.DOTALL,
        )
        duration_match = re.search(r"([\d.]+)\s*s", cells[2], flags=re.IGNORECASE)
        detail_match = re.search(
            r"<pre>(.*?)</pre>",
            cells[0],
            flags=re.IGNORECASE | re.DOTALL,
        )
        if not name_match or not status_match:
            continue

        cases.append({
            "name": html.unescape(re.sub(r"<[^>]+>", "", name_match.group(1))).strip(),
            "status": html.unescape(re.sub(r"<[^>]+>", "", status_match.group(1))).strip().upper(),
            "duration": float(duration_match.group(1)) if duration_match else 0.0,
            "details": html.unescape(detail_match.group(1)) if detail_match else "",
        })

    return cases


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(int((len(ordered) - 1) * percentile), len(ordered) - 1)
    return ordered[index]


def _read_jmeter(path: Path) -> tuple[list[dict], dict]:
    samples = []
    timestamps = []
    virtual_users = set()
    groups = {}
    with path.open(newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            elapsed = float(row.get("elapsed") or 0)
            success = (row.get("success") or "").strip().lower() == "true"
            timestamp = row.get("timeStamp", "")
            if timestamp.isdigit():
                timestamps.append(int(timestamp))
            label = row.get("label") or "JMeter sample"
            sample = {
                "success": success,
                "duration": elapsed / 1000,
                "response_code": row.get("responseCode") or "unknown",
                "failure": (row.get("failureMessage") or "").strip(),
            }
            if re.search(r"-\d+$", label):
                continue
            samples.append(sample)
            thread_name = (row.get("threadName") or "").strip()
            if thread_name:
                virtual_users.add(thread_name)
            groups.setdefault(label, []).append(sample)

    durations = [sample["duration"] for sample in samples]
    passed = sum(sample["success"] for sample in samples)
    failed = len(samples) - passed
    span_seconds = (max(timestamps) - min(timestamps)) / 1000 if len(timestamps) > 1 else 0

    metrics = {
        "Samples": len(samples),
        "Successful": passed,
        "Errors": failed,
        "Error rate": f"{(failed / len(samples) * 100):.2f}%" if samples else "N/A",
        "Virtual users": len(virtual_users) if virtual_users else "N/A",
        "Average": f"{statistics.mean(durations):.2f}s" if durations else "N/A",
        "Median": f"{statistics.median(durations):.2f}s" if durations else "N/A",
        "95th percentile": f"{_percentile(durations, 0.95):.2f}s" if durations else "N/A",
        "Throughput": f"{len(samples) / span_seconds:.2f} requests/s" if span_seconds > 0 else "N/A",
    }

    cases = []
    for label, group in groups.items():
        group_errors = [sample for sample in group if not sample["success"]]
        response_codes = Counter(sample["response_code"] for sample in group_errors)
        details = (
            f'{len(group_errors)} of {len(group)} requests failed '
            f'({len(group_errors) / len(group) * 100:.2f}%).'
        )
        if response_codes:
            details += " Failed response codes: " + ", ".join(
                f"{code} ({count})" for code, count in sorted(response_codes.items())
            ) + "."
        failure_messages = sorted({sample["failure"] for sample in group_errors if sample["failure"]})
        if failure_messages:
            details += " Assertion: " + failure_messages[0]
        case_durations = [sample["duration"] for sample in group]
        cases.append({
            "name": f"{label} ({len(group)} requests)",
            "status": "FAILED" if group_errors else "PASSED",
            "duration": statistics.mean(case_durations),
            "details": details if group_errors else "",
        })

    return cases, metrics


def _suite(name: str, cases: list[dict], note: str = "", metrics: dict | None = None) -> dict:
    metrics = metrics or {}
    if not cases:
        status = "NOT RUN"
        summary = note or "No result file was supplied."
    else:
        failed = sum(case["status"] == "FAILED" for case in cases)
        skipped = sum(case["status"] == "SKIPPED" for case in cases)
        status = "FAILED" if failed or metrics.get("Errors", 0) else ("SKIPPED" if skipped else "PASSED")
        if metrics.get("Samples"):
            virtual_users = metrics.get("Virtual users")
            user_context = (
                f' from {virtual_users} virtual user{"s" if virtual_users != 1 else ""}'
                if virtual_users != "N/A" and virtual_users is not None
                else ""
            )
            summary = (
                f'{metrics["Samples"]} requests{user_context}: {metrics["Errors"]} errors '
                f'({metrics["Error rate"]}); average {metrics["Average"]}, '
                f'p95 {metrics["95th percentile"]}, throughput {metrics["Throughput"]}.'
            )
        else:
            summary = f"{len(cases)} cases: {len(cases) - failed - skipped} passed, {failed} failed, {skipped} skipped."
        if note:
            summary = f"{summary} {note}"
    return {"name": name, "status": status, "summary": summary, "cases": cases, "metrics": metrics}


def _status_class(status: str) -> str:
    return {
        "PASSED": "passed",
        "FAILED": "failed",
        "SKIPPED": "skipped",
        "NOT RUN": "not-run",
        "INCOMPLETE": "incomplete",
    }.get(status, "not-run")


def _overall_status(suites: list[dict]) -> str:
    if any(suite["status"] == "FAILED" for suite in suites):
        return "FAILED"
    if any(suite["status"] in {"NOT RUN", "SKIPPED"} for suite in suites):
        return "INCOMPLETE"
    return "PASSED"


def _quality_gate_exit_code(overall: str, fail_on: str) -> int:
    if fail_on == "failed":
        return int(overall == "FAILED")
    if fail_on == "incomplete":
        return int(overall != "PASSED")
    return 0


def _source_note(path: Path | None) -> str:
    if path is None:
        return ""
    modified = datetime.fromtimestamp(path.stat().st_mtime).astimezone()
    return f"Source: {path.name}, last modified {modified:%Y-%m-%d %H:%M:%S %Z}."


def _render_suite(suite: dict) -> str:
    metrics = "".join(
        f'<div class="metric"><span>{html.escape(str(key))}</span><strong>{html.escape(str(value))}</strong></div>'
        for key, value in suite["metrics"].items()
    )
    rows = []
    for case in suite["cases"]:
        details = (
            f'<details><summary>Details</summary><pre>{html.escape(case["details"])}</pre></details>'
            if case["details"] else ""
        )
        rows.append(
            f'<tr class="case-row" data-status="{_status_class(case["status"])}">'
            f'<td><strong>{html.escape(case["name"])}</strong>{details}</td>'
            f'<td><span class="badge {_status_class(case["status"])}">{html.escape(case["status"])}</span></td>'
            f'<td>{case["duration"]:.2f}s</td>'
            "</tr>"
        )
    case_table = (
        "<div class=\"table-wrap\"><table><thead><tr><th>Test / sample</th><th>Status</th><th>Duration</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        if rows else '<p class="empty">No results are available for this suite.</p>'
    )
    return (
        f'<section class="suite"><header><div><h2>{html.escape(suite["name"])}</h2>'
        f'<p>{html.escape(suite["summary"])}</p></div>'
        f'<span class="badge {_status_class(suite["status"])}">{html.escape(suite["status"])}</span></header>'
        f'<div class="metrics">{metrics}</div>{case_table}</section>'
    )


def _render_report(suites: list[dict], output: Path) -> None:
    overall = _overall_status(suites)
    decision = {
        "FAILED": "Review failed checks before treating this run as healthy.",
        "INCOMPLETE": "Some test suites were not run, so this report is incomplete.",
        "PASSED": "All supplied test suites passed.",
    }[overall]
    total = sum(
        suite["metrics"].get("Samples", len(suite["cases"]))
        for suite in suites
    )
    passed = sum(
        suite["metrics"].get(
            "Successful",
            sum(case["status"] == "PASSED" for case in suite["cases"]),
        )
        for suite in suites
    )
    failed = sum(
        suite["metrics"].get(
            "Errors",
            sum(case["status"] == "FAILED" for case in suite["cases"]),
        )
        for suite in suites
    )
    skipped = sum(
        sum(case["status"] == "SKIPPED" for case in suite["cases"])
        for suite in suites
    )
    not_run = sum(suite["status"] == "NOT RUN" for suite in suites)
    case_count = sum(len(suite["cases"]) for suite in suites)
    suite_cards = "".join(
        f'<div class="summary-card"><span>{html.escape(suite["name"])}</span>'
        f'<strong class="{_status_class(suite["status"])}">{html.escape(suite["status"])}</strong></div>'
        for suite in suites
    )
    sections = "".join(_render_suite(suite) for suite in suites)
    output.parent.mkdir(parents=True, exist_ok=True)
    report = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Combined QA Test Report</title>
<style>
:root {{ color-scheme: light; font-family: "Segoe UI", Arial, sans-serif; color: #172033; background: #f3f6fb; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; padding: 36px 20px; background: radial-gradient(ellipse at top left,#e5edfc 0,transparent 36%),#f4f6fa; }}
main {{ max-width: 1220px; margin: auto; }}
.eyebrow {{ margin: 0 0 10px; color: #a9c5ff; font-size: 11px; font-weight: 800; letter-spacing: .16em; text-transform: uppercase; }}
.hero {{ position: relative; overflow: hidden; padding: 34px 38px; border: 1px solid #253e68; border-radius: 20px; color: white; background: linear-gradient(115deg,#101b31,#1c3c68 62%,#27568d); box-shadow: 0 18px 42px #162b4b24; }}
.hero:after {{ position: absolute; right: -80px; bottom: -180px; width: 420px; height: 420px; border: 1px solid #ffffff18; border-radius: 50%; box-shadow: 0 0 0 34px #ffffff08,0 0 0 68px #ffffff06; content: ""; }}
.hero h1 {{ position: relative; z-index: 1; margin: 0; font-size: clamp(27px,4vw,40px); letter-spacing: -.035em; }}
.hero p {{ position: relative; z-index: 1; max-width: 680px; color: #d4e0f3; line-height: 1.55; }}
.generated {{ margin: 12px 0 0; color: #afc5e5 !important; font-size: 13px; }}
.overall {{ position: relative; z-index: 1; display: inline-flex; align-items: center; gap: 8px; margin-top: 8px; padding: 8px 13px; border: 1px solid #ffffff42; border-radius: 99px; color: white; background: #ffffff12; font-size: 12px; font-weight: 800; letter-spacing: .06em; }}
.overall:before {{ width: 8px; height: 8px; border-radius: 50%; background: currentColor; content: ""; }}
.summary {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(145px,1fr)); gap: 12px; margin: 20px 0; }}
.summary-card,.suite {{ background: #fff; border: 1px solid #e3e8f0; border-radius: 15px; box-shadow: 0 7px 22px #172b4d0a; }}
.summary-card {{ min-height: 94px; padding: 17px 18px; }}
.summary-card span,.metric span {{ display: block; color: #718096; font-size: 12px; font-weight: 650; }}
.summary-card strong {{ display:block; margin-top:10px; color: #1d2b42; font-size: 23px; letter-spacing: -.025em; }}
.summary-card strong.passed,.summary-card strong.failed,.summary-card strong.skipped,.summary-card strong.not-run {{ display: inline-block; margin-top: 11px; font-size: 12px; }}
.suite {{ margin: 16px 0; padding: 24px; }}
.suite header {{ display:flex; justify-content:space-between; align-items:flex-start; gap:16px; padding-bottom: 16px; border-bottom: 1px solid #edf0f5; }}
.suite h2 {{ margin:0; color: #1b2b44; font-size:21px; letter-spacing: -.02em; }}
.suite header p {{ max-width: 850px; color:#68758a; margin:7px 0 0; font-size: 13px; line-height: 1.55; }}
.metrics {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); gap:10px; margin:16px 0; }}
.metric {{ padding:12px 14px; border: 1px solid #edf0f5; background:linear-gradient(145deg,#fafbfd,#f5f7fb); border-radius:11px; }}
.metric strong {{ display:block; margin-top:6px; color: #25344d; font-size: 17px; }}
.badge {{ flex:0 0 auto; display:inline-flex; align-items:center; gap:6px; padding:7px 11px; border-radius:99px; font-size:11px; font-weight:800; letter-spacing:.035em; }}
.passed {{ color:#087443; background:#e1f6eb; }} .failed {{ color:#ad263d; background:#fde8ec; }}
.skipped {{ color:#95600a; background:#fff3d6; }} .not-run,.incomplete {{ color:#2456a6; background:#e7efff; }}
.report-tools {{ display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin:18px 0; padding:14px 16px; border:1px solid #e3e8f0; border-radius:13px; background:#fff; }}
.report-tools label {{ color:#4b5a70; font-size:12px; font-weight:750; }}
.report-tools input,.report-tools select {{ min-height:38px; padding:8px 11px; border:1px solid #d6deea; border-radius:8px; color:#23334c; background:#fff; font:inherit; }}
.report-tools input {{ flex:1 1 240px; }}
.report-tools input:focus,.report-tools select:focus {{ outline:3px solid #b9d1ff; border-color:#4c7dd0; }}
#visible-count {{ margin-left:auto; color:#718096; font-size:12px; }}
.table-wrap {{ overflow-x:auto; border:1px solid #edf0f5; border-radius:10px; }}
table {{ width:100%; border-collapse:collapse; }}
th {{ text-align:left; color:#68758a; background:#f7f9fc; font-size:10px; letter-spacing:.08em; text-transform:uppercase; }}
th,td {{ padding:13px 14px; border-bottom:1px solid #edf0f5; vertical-align:top; }}
tbody tr:last-child td {{ border-bottom:0; }} tbody tr:hover {{ background:#fafcff; }}
td strong {{ color:#2c3b52; font-size:13px; font-weight:650; overflow-wrap:anywhere; }}
td:last-child {{ color:#526177; white-space:nowrap; font-variant-numeric:tabular-nums; }}
details {{ margin-top:8px; color:#a52c40; font-size:12px; }}
summary {{ cursor:pointer; font-weight:700; }} pre {{ max-height:260px; overflow:auto; white-space:pre-wrap; overflow-wrap:anywhere; padding:12px; color:#75404a; background:#fff5f6; border:1px solid #fae3e7; border-radius:8px; }}
.empty {{ padding:16px; color:#68758a; }} footer {{ text-align:center; color:#8994a6; font-size:12px; padding:22px 14px; }}
@media(max-width:600px) {{ body {{padding:16px 10px}} .suite {{padding:16px}} .hero {{padding:24px 21px}} .suite header {{flex-direction:column}} #visible-count {{margin-left:0}} th,td {{padding:10px}} }}
</style>
</head>
<body><main>
<div class="hero"><p class="eyebrow">Quality engineering · test summary</p><h1>Combined QA report</h1>
<p>One view of browser checks, API validation, and performance results.</p>
<p class="generated">Generated {datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")}</p>
<span class="overall {_status_class(overall)}">{html.escape(overall)}</span></div>
<div class="summary">
<div class="summary-card"><span>Completed checks / samples</span><strong>{total}</strong></div>
<div class="summary-card"><span>Passed</span><strong class="passed">{passed}</strong></div>
<div class="summary-card"><span>Failed</span><strong class="failed">{failed}</strong></div>
<div class="summary-card"><span>Skipped</span><strong class="skipped">{skipped}</strong></div>
<div class="summary-card"><span>Suites not run</span><strong class="not-run">{not_run}</strong></div>
{suite_cards}
</div>
<div class="report-tools" role="search">
<label for="report-search">Find a check</label>
<input id="report-search" type="search" placeholder="Search test or sampler name..." autocomplete="off">
<label for="status-filter">Status</label>
<select id="status-filter"><option value="">All statuses</option><option value="failed">Failed</option><option value="passed">Passed</option><option value="skipped">Skipped</option></select>
<span id="visible-count" aria-live="polite"></span>
</div>
<aside class="report-tools" aria-label="Run interpretation"><strong>{html.escape(decision)}</strong>
<span id="empty-results" class="empty" hidden>No results match these filters.</span></aside>
{sections}
<footer>Generated locally from available test result files. Performance samples and functional test cases are shown together; interpret their counts separately.</footer>
</main><script>
(() => {{
  const rows = Array.from(document.querySelectorAll(".case-row"));
  const search = document.getElementById("report-search");
  const status = document.getElementById("status-filter");
  const count = document.getElementById("visible-count");
  const empty = document.getElementById("empty-results");
  const update = () => {{
    const query = search.value.trim().toLowerCase();
    const selectedStatus = status.value;
    let visible = 0;
    rows.forEach((row) => {{
      const matches = row.textContent.toLowerCase().includes(query)
        && (!selectedStatus || row.dataset.status === selectedStatus);
      row.hidden = !matches;
      if (matches) visible += 1;
    }});
    count.textContent = `${{visible}} of ${{rows.length}} checks shown`;
    empty.hidden = visible !== 0 || rows.length === 0;
  }};
  search.addEventListener("input", update);
  status.addEventListener("change", update);
  update();
}})();
</script></body></html>"""
    output.write_text(report, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Combine Playwright, Newman, and JMeter results into one HTML report.")
    parser.add_argument("--playwright-html", type=Path, help="Existing Playwright HTML report.")
    parser.add_argument("--playwright-junit", type=Path, help="Pytest JUnit XML report.")
    parser.add_argument("--newman-junit", type=Path, help="Newman JUnit XML report.")
    parser.add_argument("--jmeter-jtl", type=Path, help="JMeter CSV-format JTL file.")
    parser.add_argument("--newman-note", default="", help="Reason Newman results are not available.")
    parser.add_argument("--jmeter-note", default="", help="Reason JMeter results are not available.")
    parser.add_argument("--output", type=Path, help="Output HTML path.")
    parser.add_argument(
        "--fail-on",
        choices=("none", "failed", "incomplete"),
        default="none",
        help="Return a non-zero exit code for failed suites or incomplete reports.",
    )
    args = parser.parse_args()

    playwright_cases = []
    playwright_source = None
    if args.playwright_junit:
        playwright_cases = _read_junit(args.playwright_junit)
        playwright_source = args.playwright_junit
    elif args.playwright_html:
        playwright_cases = _read_playwright_html(args.playwright_html)
        playwright_source = args.playwright_html
    else:
        available_reports = sorted(REPORTS_DIR.glob("playwright_automation_report_*.html"))
        if available_reports:
            playwright_source = available_reports[-1]
            playwright_cases = _read_playwright_html(playwright_source)

    newman_cases = _read_junit(args.newman_junit) if args.newman_junit else []
    jmeter_cases, jmeter_metrics = _read_jmeter(args.jmeter_jtl) if args.jmeter_jtl else ([], {})

    jmeter_note = args.jmeter_note or _source_note(args.jmeter_jtl)
    if not args.jmeter_jtl and not jmeter_note:
        jmeter_note = "JMeter result file was not provided."

    suites = [
        _suite(
            "Playwright UI",
            playwright_cases,
            _source_note(playwright_source) if playwright_cases else "No Playwright report was found.",
        ),
        _suite(
            "Postman / Newman API",
            newman_cases,
            args.newman_note or _source_note(args.newman_junit) or "Newman result file was not provided.",
        ),
        _suite("JMeter performance", jmeter_cases, jmeter_note, jmeter_metrics),
    ]

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output = args.output or REPORTS_DIR / f"combined_qa_report_{timestamp}.html"
    _render_report(suites, output)
    print(f"Combined report: {output}")
    print("Suites: " + ", ".join(f"{suite['name']}={suite['status']}" for suite in suites))
    exit_code = _quality_gate_exit_code(_overall_status(suites), args.fail_on)
    if exit_code:
        print(f"Quality gate failed (--fail-on {args.fail_on}).")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
