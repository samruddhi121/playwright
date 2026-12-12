[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

$baseUrl = $env:PLAYWRIGHT_BASE_URL
if ([string]::IsNullOrWhiteSpace($baseUrl)) {
    throw "Set PLAYWRIGHT_BASE_URL to the approved Preprod URL before continuing."
}

try {
    $target = [Uri]$baseUrl
} catch {
    throw "PLAYWRIGHT_BASE_URL must be an absolute Preprod URL."
}

if (
    -not $target.IsAbsoluteUri -or
    $target.Host -ine "dbtm-stage-admin.poweredsportstech.com" -or
    $target.AbsolutePath -ne "/" -or
    $target.Query -or
    $target.UserInfo -or
    $target.Scheme -notin @("http", "https")
) {
    throw "The full suite is restricted to the Preprod admin root URL."
}

$requiredVariables = @(
    "PLAYWRIGHT_ADMIN_EMAIL",
    "PLAYWRIGHT_ADMIN_PASSWORD",
    "PLAYWRIGHT_CENTRE_ADMIN_EMAIL",
    "PLAYWRIGHT_CENTRE_ADMIN_PASSWORD",
    "PLAYWRIGHT_SETUP_INITIAL_PASSWORD",
    "PLAYWRIGHT_SETUP_NEW_PASSWORD"
)
$missingVariables = @(
    $requiredVariables | Where-Object {
        [string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($_))
    }
)
if ($missingVariables.Count -gt 0) {
    throw "Set these local environment variables first: $($missingVariables -join ', '). See TESTING_GUIDE.md."
}

if ($target.Scheme -ne "https") {
    Write-Warning "HTTP does not encrypt credentials or session cookies. Prefer Preprod HTTPS."
    $httpConfirmation = Read-Host "Type RUN OVER HTTP to continue"
    if ($httpConfirmation -cne "RUN OVER HTTP") {
        throw "Cancelled because the Preprod URL uses HTTP."
    }
}

Write-Warning "This full suite creates persistent Preprod device, centre, trainer, trainee, batch, camp, and joining-code records."
$confirmation = Read-Host "Type RUN FULL PREPROD SUITE to continue"
if ($confirmation -cne "RUN FULL PREPROD SUITE") {
    throw "Cancelled; no tests were started."
}

python -m pytest -m "qa_mutation or not qa_mutation" -s
exit $LASTEXITCODE
