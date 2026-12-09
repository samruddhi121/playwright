# API and performance test setup

The current Playwright project targets the QA admin web application. Its list
screens use authenticated MVC/XHR requests that return HTML, rather than a
separate JSON REST API. The Postman and JMeter files here exercise the
read-only trainee-list request discovered from that application.

HTTP sends account credentials and session cookies without transport
encryption. Use the HTTP JMeter plan only for the specifically approved,
isolated QA environment and dedicated QA test accounts. Do not use this setup on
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

Only after valid QA HTTPS is available, configure `QA_ADMIN_EMAIL` and
`QA_ADMIN_PASSWORD` as protected CI secrets. Never send these credentials over
HTTP from a hosted runner.

## JMeter

The JMeter plans are deliberately read-only. By default, each virtual user
signs in once, loads the trainee-list page to obtain its centre code, then
repeatedly posts the list filters with a 1–3 second think time. The optional
trainer scenario signs in with a dedicated trainer account and repeatedly
loads the trainer-list page. Neither scenario creates, updates, or deletes
data.

1. Apache JMeter 5.6.3 is installed locally. Open a new PowerShell window and
   verify it with `jmeter -v`. If the command is not yet available in the
   current terminal, use
   `C:\Users\samru\AppData\Local\Programs\JMeter\bin\jmeter.bat -v`.
2. Copy `performance-tests/jmeter/jmeter.local.properties.example` to
   `performance-tests/jmeter/jmeter.local.properties`.
3. If you have an older local properties file with `adminEmail` and
   `adminPassword`, the runner migrates those values into a Git-ignored,
   one-account CSV without printing them. For a fresh setup or multi-user run,
   copy `performance-tests/jmeter/jmeter.accounts.csv.example` to
   `performance-tests/jmeter/jmeter.accounts.csv` and replace the placeholders
   with one unique QA account per virtual user. Use no header row and never
   commit or share the local file.
4. From the project folder, run a one-user, one-minute check:

   ```powershell
   .\tools\run_jmeter_qa.ps1
   ```

To run the read-only trainer-list scenario, put a dedicated trainer QA
account in the first row of the ignored CSV, then run:

```powershell
.\tools\run_jmeter_qa.ps1 -Scenario trainer
```

For multiple trainer virtual users, provide one unique trainer account per
thread. The trainer scenario uses
`performance-tests/jmeter/qa-trainer-list.jmx`; it does not create or update
trainer records. A successful response must contain the **Add Trainer** control,
so a permissions or route mismatch fails visibly instead of being counted as
a valid trainer-list sample. Do not copy credentials from codegen recordings
into tracked files or chat.

The script generates a unique run ID, validates that there is a unique account
for every virtual user, and opens the JMeter and combined HTML reports. To run
the approved 10-user baseline, first confirm an approved QA test window and
provide 10 unique accounts, then run:

```powershell
.\tools\run_jmeter_qa.ps1 -Threads 10 -RampSeconds 60 -DurationSeconds 300
```

Set `-Threads` to the number of unique account rows you have. Results go under
the ignored `reports/` folder. Review error rate, throughput, and response-time
percentiles against agreed service-level targets; no latency threshold is
configured because none was provided. Stop the run if the QA environment
becomes unstable.

For CI, keep the account CSV in a protected secret and use a manual,
environment-approved QA workflow. Do not send login credentials over HTTP
from a hosted runner; only enable authenticated CI tests once valid HTTPS is
available.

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

Run trainer-module tests with:

```powershell
python -m pytest -m trainer tests\test_trainer.py
```

The trainer-list check is read-only. The form/create checks create one trainer
joining code if none is available; the create test also adds a uniquely named
QA trainer record. These records are not deleted. Run these checks only
against the approved QA environment.

The trainee creation, bulk-upload, and free-registration tests also create QA
trainee records and do not clean them up. Free registration requires an
available trainee joining code.

## Centre registration

Run the centre-registration suite with:

```powershell
python -m pytest -m centre tests\test_centre_registration.py
```

The non-mutating checks cover the admin Add Centre form, the public
Device/Centre Registration tab, and rejection of an unknown device code.
The empty-submit and valid-device-code checks are also opt-in because they
submit a form or interact with a code that may be reserved by the application.
The valid-code check requires an unused QA code in
`PLAYWRIGHT_CENTRE_PUBLIC_DEVICE_CODE`.

Admin centre tests require a superadmin account, separate from the regular
admin account used by the rest of the suite. Configure it locally using
`PLAYWRIGHT_CENTRE_ADMIN_EMAIL` and `PLAYWRIGHT_CENTRE_ADMIN_PASSWORD`; tests
skip when either value is missing. Do not copy credentials from the codegen
recording into the repository.

Two end-to-end checks create persistent QA data and consume their device
codes. All four QA-mutating checks are skipped unless explicitly enabled. Set
separate unused codes for `PLAYWRIGHT_CENTRE_ADMIN_DEVICE_CODE` and
`PLAYWRIGHT_CENTRE_PUBLIC_DEVICE_CODE`, then opt in for that run:

```powershell
$env:PLAYWRIGHT_CENTRE_ADMIN_DEVICE_CODE = "<unused-admin-device-code>"
$env:PLAYWRIGHT_CENTRE_PUBLIC_DEVICE_CODE = "<unused-public-device-code>"
$env:PLAYWRIGHT_CENTRE_ADMIN_EMAIL = "<superadmin-email>"
$env:PLAYWRIGHT_CENTRE_ADMIN_PASSWORD = "<superadmin-password>"
$env:PLAYWRIGHT_RUN_CENTRE_MUTATION_TESTS = "1"
python -m pytest -m centre tests\test_centre_registration.py
```

The country, region, and city defaults follow the QA data used in the
recording. Override them with `PLAYWRIGHT_CENTRE_COUNTRY`,
`PLAYWRIGHT_CENTRE_REGION`, and `PLAYWRIGHT_CENTRE_CITY` if needed. Do not
reuse a device serial code between the two successful registration tests or
run them against production.
