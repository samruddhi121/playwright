# API and performance test setup

The current Playwright project targets the QA admin web application. Its list
screens use authenticated MVC/XHR requests that return HTML, rather than a
separate JSON REST API. The Postman and JMeter files here exercise the
read-only trainee-list request discovered from that application.

HTTP sends account credentials and session cookies without transport
encryption. Use the HTTP JMeter plan only for the specifically approved,
isolated QA environment and a dedicated test account. Do not use this setup on
production, public networks, or shared accounts. The Postman collection still
requires HTTPS.

## Postman

1. Import `api-tests/qa-readonly.postman_collection.json`.
2. Import and select `api-tests/qa.postman_environment.json`.
3. Set `adminEmail` and `adminPassword` in the selected environment only after
   valid HTTPS is available. Keep credentials local; do not commit an exported
   environment containing them.
4. Run the collection in order. The login request captures its anti-forgery
   token, and the trainee-list page request captures the selected centre code.
   Postman retains the session cookies for the list request.

The collection checks the login flow, trainee-list page, and the
`POST /DBTMTraineeDetails/List` XHR endpoint. Responses from that endpoint are
HTML, so it checks the HTTP status and response content type rather than
expecting JSON.

For a command-line or CI run with Newman installed, provide credentials as
secret environment variables and pass them to the collection at runtime:

```powershell
newman run api-tests\qa-readonly.postman_collection.json `
  -e api-tests\qa.postman_environment.json `
  --env-var "adminEmail=$env:QA_ADMIN_EMAIL" `
  --env-var "adminPassword=$env:QA_ADMIN_PASSWORD"
```

In CI, configure `QA_ADMIN_EMAIL` and `QA_ADMIN_PASSWORD` as repository or
pipeline secrets. Run this functional check and the Playwright smoke suite on
normal builds; schedule JMeter separately for an approved QA test window.

## JMeter

The JMeter plan is deliberately read-only. Each virtual user signs in once,
loads the trainee-list page to obtain its centre code, then repeatedly posts
the list filters with a 1–3 second think time. It does not create, update, or
delete data.

1. Apache JMeter 5.6.3 is installed locally. Open a new PowerShell window and
   verify it with `jmeter -v`. If the command is not yet available in the
   current terminal, use
   `C:\Users\samru\AppData\Local\Programs\JMeter\bin\jmeter.bat -v`.
2. Copy `performance-tests/jmeter/jmeter.local.properties.example` to
   `performance-tests/jmeter/jmeter.local.properties`.
3. Enter the dedicated QA test-account credentials in the local copy. Keep
   this file local and do not commit or share it.
4. Run this baseline only during an approved QA test window:

   ```powershell
   $runId = Get-Date -Format yyyyMMdd-HHmmss
   jmeter -q performance-tests\jmeter\jmeter.local.properties -n `
     -t performance-tests\jmeter\qa-trainee-list.jmx `
     -l "reports\jmeter-qa-$runId.jtl" `
     -e -o "reports\jmeter-qa-html-$runId"
   ```

The approved baseline defaults to 10 users, a 60-second ramp-up, and a 5-minute
duration. Results go under the ignored `reports/` folder. Review error rate,
throughput, and response-time percentiles against your service-level targets
before increasing load. No latency pass threshold is configured because none
was provided. Stop the run if the QA environment becomes unstable.

## One combined HTML report

The combined report reads the latest Playwright report from `reports/` by
default. Before API/JMeter runs are available, generate it with explicit
blocker notes:

```powershell
python tools\generate_combined_report.py `
  --newman-note "Not run: QA HTTPS certificate must be fixed first." `
  --jmeter-note "Not run: JMeter is not installed; QA HTTPS certificate must be fixed."
```

After running Newman and JMeter, supply their result files to include their
individual cases and performance metrics:

```powershell
python tools\generate_combined_report.py `
  --newman-junit reports\newman-api-results.xml `
  --jmeter-jtl reports\jmeter-qa-results.jtl
```

For a CI quality gate, add `--fail-on incomplete` when all three suites are
required. The HTML report is still written, but the command exits non-zero if
any suite fails, is skipped, or has no result file. Use `--fail-on failed` if
missing suites are allowed but actual test failures should fail the job. The
default `--fail-on none` only generates the report.

The report shows each input file name and its last-modified time so you can
spot stale results. Pass the exact Playwright, Newman, and JMeter files from
the same run when comparing a release; otherwise the latest discovered
Playwright report may be from an earlier run. JMeter reports also show the
virtual-user count found in the result file. A one-user run validates the
request flow, not capacity under load.

For Newman, request its JUnit reporter:

```powershell
newman run api-tests\qa-readonly.postman_collection.json `
  -e api-tests\qa.postman_environment.json `
  --env-var "adminEmail=$env:QA_ADMIN_EMAIL" `
  --env-var "adminPassword=$env:QA_ADMIN_PASSWORD" `
  -r cli,junit --reporter-junit-export reports\newman-api-results.xml
```

The combined HTML file is written to `reports/combined_qa_report_*.html`.
Suites without result files appear as **NOT RUN**, not as passing.

Run the browser smoke suite with:

```powershell
python -m pytest -m smoke tests\test_smoke.py
```
