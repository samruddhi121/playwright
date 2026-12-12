[CmdletBinding()]
param(
    [ValidateRange(1, 10)]
    [int]$Threads = 1,

    [ValidateRange(1, 300)]
    [int]$RampSeconds = 1,

    [ValidateRange(10, 3600)]
    [int]$DurationSeconds = 60,

    [ValidateSet("trainee", "trainer")]
    [string]$Scenario = "trainee"
)

$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location -LiteralPath $projectRoot

$propertiesFile = "performance-tests\jmeter\jmeter.local.properties"
$accountsRelativePath = "performance-tests\jmeter\jmeter.accounts.csv"
switch ($Scenario) {
    "trainer" {
        $testPlan = "performance-tests\jmeter\qa-trainer-list.jmx"
    }
    default {
        $testPlan = "performance-tests\jmeter\qa-trainee-list.jmx"
    }
}

if (-not (Test-Path -LiteralPath $propertiesFile -PathType Leaf)) {
    throw "Missing $propertiesFile. Copy it from the .example file and configure the QA host."
}

if (-not (Test-Path -LiteralPath $accountsRelativePath -PathType Leaf)) {
    if ($Scenario -eq "trainer") {
        throw "Trainer scenario requires a dedicated trainer QA account in $accountsRelativePath. Add it locally; legacy admin credentials are not used for this scenario."
    }

    $legacyLines = Get-Content -LiteralPath $propertiesFile
    $emailLine = $legacyLines | Where-Object { $_ -match "^adminEmail=" } | Select-Object -First 1
    $passwordLine = $legacyLines | Where-Object { $_ -match "^adminPassword=" } | Select-Object -First 1
    if (-not $emailLine -or -not $passwordLine) {
        throw "Missing $accountsRelativePath and no legacy account was found. Copy jmeter.accounts.csv.example and add QA account rows."
    }

    $email = $emailLine.Substring("adminEmail=".Length)
    $password = $passwordLine.Substring("adminPassword=".Length)
    if ([string]::IsNullOrWhiteSpace($email) -or [string]::IsNullOrWhiteSpace($password)) {
        throw "Missing $accountsRelativePath. Add valid QA credentials to the local account CSV."
    }

    $csvEmail = '"' + $email.Replace('"', '""') + '"'
    $csvPassword = '"' + $password.Replace('"', '""') + '"'
    $accountsPath = Join-Path $projectRoot $accountsRelativePath
    $utf8WithoutBom = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllText(
        $accountsPath,
        "$csvEmail,$csvPassword$([Environment]::NewLine)",
        $utf8WithoutBom
    )
    Write-Host "Created the ignored one-account CSV from your existing local settings. Add more unique rows for multi-user runs."
}

$accountsFile = (Resolve-Path -LiteralPath $accountsRelativePath).Path
$accounts = @(Import-Csv -LiteralPath $accountsFile -Header Email, Password)
if ($accounts.Count -lt $Threads) {
    throw "The account CSV has $($accounts.Count) rows but Threads is $Threads. Add one account row per virtual user."
}

$selectedAccounts = @($accounts | Select-Object -First $Threads)
if ($selectedAccounts | Where-Object {
        [string]::IsNullOrWhiteSpace($_.Email) -or
        [string]::IsNullOrWhiteSpace($_.Password) -or
        $_.Email -match "example\.invalid" -or
        $_.Password -match "REPLACE_WITH_PASSWORD"
    }) {
    throw "Replace all placeholder or empty values in the first $Threads account rows."
}

$uniqueEmails = @(
    $selectedAccounts |
        ForEach-Object { $_.Email.Trim().ToLowerInvariant() } |
        Sort-Object -Unique
)
if ($uniqueEmails.Count -ne $Threads) {
    throw "The first $Threads account rows must contain a different QA account for each virtual user."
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
$jtlFile = "reports\jmeter-$Scenario-$runId.jtl"
$dashboardFolder = "reports\jmeter-$Scenario-html-$runId"
$dashboardFile = Join-Path $dashboardFolder "index.html"
$combinedReport = "reports\combined_qa_report_$runId.html"

New-Item -ItemType Directory -Path "reports" -Force | Out-Null

$jmeterArgs = @(
    "-q", $propertiesFile,
    "-n",
    "-t", $testPlan,
    "-l", $jtlFile,
    "-e",
    "-o", $dashboardFolder
)

$jmeterArgs += @(
    "-JaccountsFile=$accountsFile",
    "-Jthreads=$Threads",
    "-JrampSeconds=$RampSeconds",
    "-JdurationSeconds=$DurationSeconds"
)
Write-Host "Starting the $Scenario scenario with $Threads virtual user(s) for $DurationSeconds seconds."
Write-Host "Run ID: $runId"
& $jmeterPath @jmeterArgs
if ($LASTEXITCODE -ne 0) {
    throw "JMeter exited with code $LASTEXITCODE. See the JMeter output above."
}

$samples = @(Import-Csv -LiteralPath $jtlFile)
if ($samples.Count -eq 0) {
    throw "JMeter produced zero samples. Check the QA account file and JMeter errors; no performance report was created."
}

& python tools\generate_combined_report.py --jmeter-jtl $jtlFile --output $combinedReport
if ($LASTEXITCODE -ne 0) {
    throw "Combined report generation failed with exit code $LASTEXITCODE."
}

Write-Host "JMeter results: $jtlFile"
Write-Host "Combined report: $combinedReport"
if (Test-Path -LiteralPath $dashboardFile -PathType Leaf) {
    Write-Host "JMeter dashboard: $dashboardFile"
    Invoke-Item -LiteralPath $dashboardFile
} else {
    Write-Warning "JMeter did not produce its HTML dashboard. The combined report is available at $combinedReport."
}
Invoke-Item -LiteralPath $combinedReport
