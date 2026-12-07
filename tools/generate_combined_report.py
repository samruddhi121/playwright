import argparse
import csv
import html
import re
import statistics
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
            summary = (
                f'{metrics["Samples"]} requests: {metrics["Errors"]} errors '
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
            "<tr>"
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
    if any(suite["status"] == "FAILED" for suite in suites):
        overall = "FAILED"
    elif any(suite["status"] == "NOT RUN" for suite in suites):
        overall = "INCOMPLETE"
    else:
        overall = "PASSED"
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
:root {{ font-family: "Segoe UI", Arial, sans-serif; color: #172033; background: #f3f6fb; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; padding: 32px 18px; }}
main {{ max-width: 1180px; margin: auto; }}
.hero {{ padding: 28px 32px; border-radius: 18px; color: white; background: linear-gradient(120deg,#14213d,#31558b); }}
.hero h1 {{ margin: 0; font-size: clamp(24px,4vw,36px); }}
.hero p {{ color: #d3def0; margin-bottom: 0; }}
.overall {{ display: inline-block; margin-top: 16px; padding: 8px 14px; border: 1px solid #ffffff55; border-radius: 99px; font-weight: 700; }}
.summary {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(140px,1fr)); gap: 12px; margin: 18px 0; }}
.summary-card,.suite {{ background: white; border: 1px solid #e4e9f1; border-radius: 14px; box-shadow: 0 5px 16px #18274b0a; }}
.summary-card {{ padding: 16px; }} .summary-card span,.metric span {{ display: block; color: #68758a; font-size: 13px; }}
.summary-card strong {{ display:block; margin-top:8px; font-size: 20px; }}
.suite {{ margin: 16px 0; padding: 22px; }}
.suite header {{ display:flex; justify-content:space-between; align-items:flex-start; gap:16px; }}
.suite h2 {{ margin:0; font-size:20px; }} .suite header p {{ color:#68758a; margin:6px 0 0; }}
.metrics {{ display:flex; flex-wrap:wrap; gap:10px; margin:14px 0; }}
.metric {{ padding:10px 13px; min-width:125px; background:#f6f8fb; border-radius:10px; }}
.metric strong {{ display:block; margin-top:4px; }}
.badge {{ flex:0 0 auto; display:inline-block; padding:6px 11px; border-radius:99px; font-size:11px; font-weight:800; }}
.passed {{ color:#087443; background:#e1f6eb; }} .failed {{ color:#ad263d; background:#fde8ec; }}
.skipped {{ color:#95600a; background:#fff3d6; }} .not-run,.incomplete {{ color:#2456a6; background:#e7efff; }}
.table-wrap {{ overflow-x:auto; }} table {{ width:100%; border-collapse:collapse; }}
th {{ text-align:left; color:#536177; background:#f5f7fb; font-size:12px; text-transform:uppercase; }}
th,td {{ padding:12px; border-bottom:1px solid #edf0f5; vertical-align:top; }}
td:last-child {{ white-space:nowrap; }} details {{ margin-top:8px; color:#a52c40; font-size:12px; }}
summary {{ cursor:pointer; font-weight:600; }} pre {{ max-height:260px; overflow:auto; white-space:pre-wrap; overflow-wrap:anywhere; padding:12px; background:#fff5f6; border-radius:8px; }}
.empty {{ padding:16px; color:#68758a; }} footer {{ text-align:center; color:#8994a6; font-size:12px; padding:14px; }}
@media(max-width:600px) {{ body {{padding:14px 10px}} .suite {{padding:15px}} .hero {{padding:22px}} }}
</style>
</head>
<body><main>
<div class="hero"><h1>Combined QA Test Report</h1>
<p>Playwright UI tests, Postman API checks, and JMeter performance samples.</p>
<p>Generated: {datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")}</p>
<span class="overall">{html.escape(overall)}</span></div>
<div class="summary">
<div class="summary-card"><span>Test cases / samples</span><strong>{total}</strong></div>
<div class="summary-card"><span>Passed</span><strong class="passed">{passed}</strong></div>
<div class="summary-card"><span>Failed</span><strong class="failed">{failed}</strong></div>
<div class="summary-card"><span>Skipped</span><strong class="skipped">{skipped}</strong></div>
<div class="summary-card"><span>Suites not run</span><strong class="not-run">{not_run}</strong></div>
{suite_cards}
</div>
{sections}
<footer>Generated locally from available test result files.</footer>
</main></body></html>"""
    output.write_text(report, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Combine Playwright, Newman, and JMeter results into one HTML report.")
    parser.add_argument("--playwright-html", type=Path, help="Existing Playwright HTML report.")
    parser.add_argument("--playwright-junit", type=Path, help="Pytest JUnit XML report.")
    parser.add_argument("--newman-junit", type=Path, help="Newman JUnit XML report.")
    parser.add_argument("--jmeter-jtl", type=Path, help="JMeter CSV-format JTL file.")
    parser.add_argument("--newman-note", default="", help="Reason Newman results are not available.")
    parser.add_argument("--jmeter-note", default="", help="Reason JMeter results are not available.")
    parser.add_argument("--output", type=Path, help="Output HTML path.")
    args = parser.parse_args()

    playwright_cases = []
    if args.playwright_junit:
        playwright_cases = _read_junit(args.playwright_junit)
    elif args.playwright_html:
        playwright_cases = _read_playwright_html(args.playwright_html)
    else:
        available_reports = sorted(REPORTS_DIR.glob("playwright_automation_report_*.html"))
        if available_reports:
            playwright_cases = _read_playwright_html(available_reports[-1])

    newman_cases = _read_junit(args.newman_junit) if args.newman_junit else []
    jmeter_cases, jmeter_metrics = _read_jmeter(args.jmeter_jtl) if args.jmeter_jtl else ([], {})

    jmeter_note = args.jmeter_note
    if not args.jmeter_jtl and not jmeter_note:
        jmeter_note = "JMeter result file was not provided."

    suites = [
        _suite("Playwright UI", playwright_cases, "No Playwright report was found." if not playwright_cases else ""),
        _suite("Postman / Newman API", newman_cases, args.newman_note or "Newman result file was not provided."),
        _suite("JMeter performance", jmeter_cases, jmeter_note, jmeter_metrics),
    ]

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output = args.output or REPORTS_DIR / f"combined_qa_report_{timestamp}.html"
    _render_report(suites, output)
    print(f"Combined report: {output}")
    print("Suites: " + ", ".join(f"{suite['name']}={suite['status']}" for suite in suites))


if __name__ == "__main__":
    main()
