[CmdletBinding()]
param(
    [string]$BaseUrl = "https://dbtm-qa-admin.poweredsportstech.com/"
)

$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location -LiteralPath $projectRoot

try {
    $target = [Uri]$BaseUrl
} catch {
    throw "BaseUrl must be an absolute HTTPS URL."
}

$allowedHosts = @(
    "dbtm-qa-admin.poweredsportstech.com",
    "dbtm-stage-admin.poweredsportstech.com"
)
if (
    -not $target.IsAbsoluteUri -or
    $target.Scheme -ne "https" -or
    $target.Host -notin $allowedHosts -or
    $target.AbsolutePath -ne "/" -or
    $target.Query -or
    $target.UserInfo
) {
    throw "Security smoke is restricted to the approved QA or Preprod HTTPS admin root."
}

$confirmation = Read-Host "This sends a few unauthenticated GET requests to $($target.Host). Type RUN AUTHORIZED SECURITY SMOKE to continue"
if ($confirmation -cne "RUN AUTHORIZED SECURITY SMOKE") {
    throw "Cancelled; no requests were sent."
}

$jmeterCommand = Get-Command jmeter -ErrorAction SilentlyContinue
$jmeterPath = if ($jmeterCommand) { $jmeterCommand.Source } else { $null }
if (-not $jmeterPath) {
    $installedJMeter = Join-Path $env:LOCALAPPDATA "Programs\JMeter\bin\jmeter.bat"
    if (Test-Path -LiteralPath $installedJMeter -PathType Leaf) {
        $jmeterPath = $installedJMeter
    }
}
if (-not $jmeterPath) {
    throw "JMeter was not found. Open a new PowerShell window or verify the JMeter installation."
}

$runId = Get-Date -Format "yyyyMMdd-HHmmssfff"
$jtlFile = "reports\security-smoke-$runId.jtl"
$dashboardFolder = "reports\security-smoke-html-$runId"
$dashboardFile = Join-Path $dashboardFolder "index.html"
New-Item -ItemType Directory -Path "reports" -Force | Out-Null

$jmeterArgs = @(
    "-n",
    "-t", "security-tests\qa-security-smoke.jmx",
    "-l", $jtlFile,
    "-e",
    "-o", $dashboardFolder,
    "-JbaseHost=$($target.Host)"
)
Write-Host "Running the one-user, unauthenticated security smoke against $($target.Host)."
& $jmeterPath @jmeterArgs
if ($LASTEXITCODE -ne 0) {
    throw "JMeter exited with code $LASTEXITCODE. See the JMeter output above."
}

$samples = @(Import-Csv -LiteralPath $jtlFile)
if ($samples.Count -eq 0) {
    throw "JMeter produced zero samples. Review the JMeter output; no security result was produced."
}

$failedSamples = @($samples | Where-Object { $_.success -ne "true" })
Write-Host "Security smoke samples: $($samples.Count)"
Write-Host "Failed checks: $($failedSamples.Count)"
Write-Host "JTL results: $jtlFile"
if (Test-Path -LiteralPath $dashboardFile -PathType Leaf) {
    Write-Host "HTML report: $dashboardFile"
}
if ($failedSamples.Count -gt 0) {
    throw "Security smoke found $($failedSamples.Count) failed check(s). Review $jtlFile."
}
