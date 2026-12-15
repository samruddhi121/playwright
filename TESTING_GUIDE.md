# API, performance, and security-smoke setup

The current Playwright project targets the QA admin web application. Its list
screens use authenticated MVC/XHR requests that return HTML, rather than a
separate JSON REST API. The Postman and JMeter files exercise read-only
application requests.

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

Run authenticated Newman requests locally with credentials supplied through
environment variables. The hosted workflow intentionally does not run
authenticated API requests or receive these credentials.

## JMeter

JMeter is primarily a load/performance and protocol-level test tool. It can
simulate HTTP users, replay requests, check response codes/content/headers,
and report latency, throughput, and errors. It is not a penetration-testing
scanner and does not automatically find SQL injection or other
vulnerabilities. The security smoke is a separate, low-volume, unauthenticated
check—not a penetration test.

The JMeter plans are deliberately read-only. By default, each virtual user
signs in once, loads the trainee-list page to obtain its centre code, then
repeatedly posts the list filters with a 1–3 second think time. The optional
trainer scenario signs in with a dedicated trainer account and repeatedly
loads the trainer-list page. Neither performance scenario creates, updates, or
deletes data. The separate security smoke does not sign in and sends no
credentials.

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

For an initial read-only performance baseline, use one virtual user, a one
second ramp, and a 60-second run during an approved, quiet QA window:

```powershell
.\tools\run_jmeter_qa.ps1 -Threads 1 -RampSeconds 1 -DurationSeconds 60
```

Repeat the same run three times against a quiet target, and compare the JMeter
HTML/JTL results. Record the environment, build, thread count, ramp, duration,
error rate, throughput, and latency percentiles. This one-user run is a
functional baseline, not a capacity test. Do not enforce response-time or
error-rate thresholds until the service owner agrees on target values.

Security checks use a separate plan and command:

```powershell
.\tools\run_security_smoke.ps1 -BaseUrl "https://dbtm-qa-admin.poweredsportstech.com/"
```

The script allows only the approved QA/Preprod HTTPS admin roots and asks for
an explicit confirmation. It makes a few unauthenticated GET requests to check
HTTP-to-HTTPS redirection, the HTTPS login page/token and baseline security
headers, and anonymous access control. It does not use account files,
credentials, attack payloads, or high-volume traffic, and it does not disable
certificate validation. Missing-header assertions are review signals, not
proof that the application is exploitable.

The performance runner generates a unique run ID, validates one unique account
per virtual user, and opens the JMeter and combined HTML reports. For a larger
approved performance test, confirm a QA test window and provide 10 unique
accounts before running:

```powershell
.\tools\run_jmeter_qa.ps1 -Threads 10 -RampSeconds 60 -DurationSeconds 300
```

Set `-Threads` to the number of unique account rows you have. Results go under
the ignored `reports/` folder. Review error rate, throughput, and response-time
percentiles against agreed service-level targets; no latency threshold is
configured because none was provided. Stop the run if the QA environment
becomes unstable.

The GitHub workflow runs report-generation checks and a small anonymous
non-mutating smoke suite on changes. Set the optional
`PLAYWRIGHT_PUBLIC_SMOKE_BASE_URL` repository variable to the approved QA or
Preprod root; no credentials are used by that workflow. Authenticated tests
and the full data-creating suite stay local so test credentials are not sent
to a hosted runner.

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

Run the credential-free browser smoke suite with:

```powershell
python -m pytest -m public_smoke
```

The default pytest configuration excludes tests marked `qa_mutation`,
`centre_admin`, or `admin_required`, prints the 10 slowest selected tests, and
saves a screenshot after a failure under `test-results/`. It does not use a
built-in admin account. To measure the terms flow without submitting a form
or creating a record, first configure the active admin credentials as shown
below, then run:

```powershell
python -m pytest -m admin_required tests\test_smoke.py::test_registration_terms_dialog_can_be_accepted
```

For a one-off trace while debugging, use
`--tracing=retain-on-failure`. Traces may contain form values, request data,
and session information; keep them local and review/redact them before
sharing. Test artifacts are ignored by Git.

The ordinary `python -m pytest tests` command excludes tests marked
`qa_mutation`, `centre_admin`, and `admin_required`. For the authenticated
read-only smoke checks, set credentials for an active QA/Preprod admin account
locally, then select them explicitly:

```powershell
$env:PLAYWRIGHT_ADMIN_EMAIL = Read-Host "QA/Preprod admin email"
$secret = Read-Host "QA/Preprod admin password" -AsSecureString
$env:PLAYWRIGHT_ADMIN_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
python -m pytest -m "smoke and admin_required"
```

If the application displays **Please Contact Your Administrator**, the account
is not authorized for that environment; use an active test account rather than
retrying the default account. The test reports this server response directly.
Mutating tests also fail before browser launch unless `PLAYWRIGHT_BASE_URL` is
one of the explicitly allowed QA or Preprod admin roots. The full Preprod
runner applies the stricter Preprod-only confirmation gate.
To run the read-only trainer list check, use:

```powershell
python -m pytest -m "trainer and admin_required and not qa_mutation" tests\test_trainer.py
```

The trainer form check can create a trainer joining code when none is
available, so it is marked `qa_mutation` along with trainer creation. Run
those checks only through the full-suite confirmation gate described below.

The trainee creation, bulk-upload, and free-registration tests are also
marked `qa_mutation`; they create records and do not clean them up. Free
registration requires an available trainee joining code.

### Terms acceptance

On the registration forms, clicking the terms checkbox opens the terms dialog;
the application does not accept a direct checkbox toggle. The shared helper
waits for that dialog, clicks **I Agree**, and verifies the checkbox is checked.
These are condition-based Playwright waits, not fixed sleeps, so the 10-second
timeouts are maximum wait limits rather than delays added to every test.

## Centre registration

Run the public, read-only centre-registration checks with:

```powershell
python -m pytest -m "centre and not qa_mutation and not centre_admin" tests\test_centre_registration.py
```

This covers the public Device/Centre Registration tab and rejection of an
unknown device code. The centre-admin Add Centre form check is separate and
requires the dedicated superadmin credentials. Run it explicitly with:

```powershell
python -m pytest -m "centre and centre_admin and not qa_mutation" tests\test_centre_registration.py
```

Tests marked `qa_mutation` create or consume records and are excluded from
these commands. The full Preprod runner creates unique active master-device
records; successful registration checks consume their codes, and created
records are not deleted.

Admin centre tests require a dedicated superadmin account, separate from the
regular admin account used by the rest of the suite. Configure it locally
using `PLAYWRIGHT_CENTRE_ADMIN_EMAIL` and
`PLAYWRIGHT_CENTRE_ADMIN_PASSWORD`. Missing credentials fail the affected
tests instead of silently skipping them. Do not copy credentials from the
codegen recording into the repository.

The country, region, and city defaults follow the QA data used in the
recording. Override them with `PLAYWRIGHT_CENTRE_COUNTRY`,
`PLAYWRIGHT_CENTRE_REGION`, and `PLAYWRIGHT_CENTRE_CITY` if needed. Each
successful registration test creates its own device serial. Do not run these
tests against production.

### Full centre setup

`tests/test_centre_setup.py` creates a master device and centre, configures the
centre as School with Batch/Camp limits of 10, associates activities, creates
a trainer and 10 trainee joining-code slots, then creates one batch, one camp,
three Camp Users, and two Batch Users. Centre settings and activity
association are done before any training records are created. It is marked
`qa_mutation` and runs only when explicitly selected through the full-suite
confirmation gate.

For the full Preprod run, configure the local environment values in PowerShell:

```powershell
$env:PLAYWRIGHT_BASE_URL = "http://dbtm-stage-admin.poweredsportstech.com/"
$env:PLAYWRIGHT_ADMIN_EMAIL = Read-Host "Preprod regular admin email"
$secret = Read-Host "Preprod regular admin password" -AsSecureString
$env:PLAYWRIGHT_ADMIN_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
$env:PLAYWRIGHT_CENTRE_ADMIN_EMAIL = Read-Host "Preprod superadmin email"
$secret = Read-Host "Preprod superadmin password" -AsSecureString
$env:PLAYWRIGHT_CENTRE_ADMIN_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
$secret = Read-Host "Initial centre-owner password" -AsSecureString
$env:PLAYWRIGHT_SETUP_INITIAL_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
$secret = Read-Host "Replacement password if requested by the app" -AsSecureString
$env:PLAYWRIGHT_SETUP_NEW_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
$env:PLAYWRIGHT_CENTRE_SETUP_ADD_BATCH_TRAINEES_AS_OWNER = "1"
.\tools\run_preprod_tests.ps1
```

The runner only permits the Preprod admin root. It asks you to type
`RUN FULL PREPROD SUITE` before starting; if the URL is HTTP it also requires
`RUN OVER HTTP`. HTTP does not encrypt credentials or session cookies, so use
HTTPS whenever valid TLS is available. The full suite creates persistent
device, centre, trainer, trainee, batch, camp, and joining-code records. Use
dedicated accounts, confirm the environment is approved for these records,
and never run it against production or a shared environment.

The regular `python -m pytest tests` command runs the credential-free safe
subset and excludes `qa_mutation`, `centre_admin`, and `admin_required` tests.
The GitHub workflow runs anonymous non-mutating smoke tests on changes; it
does not receive credentials. The credentialed full Preprod suite is
deliberately run locally behind the confirmation prompt.

The workflow at `.github/workflows/qa-smoke.yml` runs report tests on pull
requests/pushes, then exercises the public login and registration pages
without credentials. Set the optional
`PLAYWRIGHT_PUBLIC_SMOKE_BASE_URL` repository variable to the approved QA or
Preprod admin root; otherwise it targets QA. The target is host-allowlisted.
Authenticated tests and persistent-data tests are not sent to GitHub-hosted
runners.

The local full-suite runner is the manual approval gate: it restricts the URL
to Preprod, verifies the required credentials are already set in the local
environment, and asks for an exact confirmation before running any tests.
There is a second confirmation if the target uses HTTP.

To run just the centre-registration tests, first set the Preprod base URL and
the centre superadmin credentials above, then run:

```powershell
python -m pytest -m "centre and not qa_mutation and not centre_admin" tests\test_centre_registration.py
```

For QA, change `PLAYWRIGHT_BASE_URL` to
`http://dbtm-qa-admin.poweredsportstech.com/`. To add the final two Batch
Users while logged in as the trainer instead, omit the owner-fallback flag and
set `PLAYWRIGHT_SETUP_TRAINER_INITIAL_PASSWORD` if the trainer's current
password differs from the initial owner password.

Before creating a new centre, clear any resume settings left in the current
PowerShell session:

```powershell
Get-ChildItem Env: | Where-Object { $_.Name -like "PLAYWRIGHT_CENTRE_SETUP_RESUME_*" } |
    ForEach-Object { Remove-Item -Path ("Env:" + $_.Name) }
Remove-Item Env:PLAYWRIGHT_CENTRE_SETUP_DEVICE_CODE -ErrorAction SilentlyContinue
```

For a partial run, set `PLAYWRIGHT_CENTRE_SETUP_RESUME_CENTRE` and
`PLAYWRIGHT_CENTRE_SETUP_RESUME_OWNER_EMAIL` after the centre settings and
activity association have been saved. Also set
`PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_NAME` and
`PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_EMAIL` if the trainer already exists;
`PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINEE_CODES=1` if the 10 codes exist; and
`PLAYWRIGHT_CENTRE_SETUP_RESUME_BATCH_NAME` /
`PLAYWRIGHT_CENTRE_SETUP_RESUME_CAMP_NAME` for saved records. Set
`PLAYWRIGHT_CENTRE_SETUP_RESUME_CAMP_TRAINEE_COUNT` (0-3) and the applicable
Batch User count (`PLAYWRIGHT_CENTRE_SETUP_RESUME_OWNER_BATCH_TRAINEE_COUNT`
or `PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_TRAINEE_COUNT`, each 0-2) to the
number already created. Resume values must refer to the selected environment.

Generated centre-owner and trainer emails are printed after a successful run;
passwords are not printed. If the app requires a password change, the supplied
replacement password is used. Use dedicated QA/Preprod test accounts only.
