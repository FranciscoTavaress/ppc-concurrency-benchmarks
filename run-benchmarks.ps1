
param(
    [ValidateSet("CPU", "IO", "MIXED")]
    [string]$Workload = "IO",

    [int[]]$TaskCounts = @(10, 50, 100),
    [int]$WorkerCount = 4,
    [int]$Warmups = 5,
    [int]$Measurements = 20,
    [int]$Repetitions = 3,
    [ValidateSet("exploratory", "definitive")]
    [string]$CampaignKind = "exploratory",
    [string]$ProtocolId = ""
)

$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

# Validate parameters
if ($CampaignKind -eq "definitive" -and [string]::IsNullOrWhiteSpace($ProtocolId)) {
    throw "Definitive campaigns require -ProtocolId"
}

if (@($TaskCounts | Sort-Object -Unique).Count -ne $TaskCounts.Count) {
    throw "Task counts must be unique"
}

if ($Repetitions -lt 1 -or
    $Warmups -lt 0 -or
    $Measurements -lt 1 -or
    $WorkerCount -lt 1 -or
    $TaskCounts.Count -eq 0) {
    throw "Invalid benchmark parameters"
}

foreach ($tasks in $TaskCounts) {
    if ($tasks -lt 1) {
        throw "Task counts must be positive"
    }
}

# Experimental models
$models = @(
    "SEQUENTIAL",
    "THREADS",
    "POOL",
    "COROUTINES"
)

# Prepare classpath
Write-Host "Preparing benchmark..." -ForegroundColor Cyan

& .\gradlew.bat writeMemoryClasspath --quiet

if ($LASTEXITCODE -ne 0) {
    throw "Gradle build failed"
}

$classpath = (
    Get-Content "build\memory-classpath.txt" -Raw
).Trim()

# Check external HTTP server for IO and MIXED
if ($Workload -in @("IO", "MIXED")) {
    try {
        $response = Invoke-WebRequest `
            -Uri "http://127.0.0.1:8080/work" `
            -TimeoutSec 5 `
            -UseBasicParsing

        $content = $response.Content

        if ($content -is [byte[]]) {
            $content = [System.Text.Encoding]::UTF8.GetString($content)
        }

        if ($content.Trim() -ne "OK") {
            throw "Unexpected server response"
        }
    }
    catch {
        Write-Host "HTTP server check failed." -ForegroundColor Red
        Write-Host $_.Exception.Message
        throw
    }
}

# Create a separate folder for this campaign
$campaignId = Get-Date -Format "yyyyMMdd-HHmmss"
$campaignId += "-" + [Guid]::NewGuid().ToString("N").Substring(0, 8)

$resultsDir = Join-Path (Join-Path "results" $CampaignKind.ToLowerInvariant()) $Workload.ToLowerInvariant()
$campaignDir = Join-Path $resultsDir $campaignId

New-Item -ItemType Directory -Force -Path $campaignDir |
    Out-Null

[ordered]@{
    kind = $CampaignKind.ToLowerInvariant()
    protocolId = $ProtocolId.Trim()
    workload = $Workload.ToUpperInvariant()
    taskCounts = @($TaskCounts)
    workerCount = $WorkerCount
    warmupIterations = $Warmups
    measurementIterations = $Measurements
    repetitions = $Repetitions
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $campaignDir "campaign.json") -Encoding UTF8

$timingsPath = Join-Path $campaignDir "timings.csv"
$memoryPath = Join-Path $campaignDir "memory.csv"

# Append one record at a time
function Add-CsvRow {
    param(
        [PSObject]$Row,
        [string]$Path
    )

    if (Test-Path $Path) {
        $Row | Export-Csv `
            -Path $Path `
            -NoTypeInformation `
            -Encoding UTF8 `
            -Append
    }
    else {
        $Row | Export-Csv `
            -Path $Path `
            -NoTypeInformation `
            -Encoding UTF8
    }
}

Write-Host ""
Write-Host "=== CAMPAIGN CONFIGURATION ==="
Write-Host "Workload: $Workload"
Write-Host "Task counts: $($TaskCounts -join ', ')"
Write-Host "Workers: $WorkerCount"
Write-Host "Warm-ups: $Warmups"
Write-Host "Measurements: $Measurements"
Write-Host "Repetitions: $Repetitions"
Write-Host "Output: $campaignDir"

for ($rep = 1; $rep -le $Repetitions; $rep++) {

    # Randomize configuration order
    $configurations = @(
        foreach ($tasks in $TaskCounts) {
            foreach ($model in $models) {
                [PSCustomObject]@{
                    Tasks = $tasks
                    Model = $model
                }
            }
        }
    ) | Get-Random -Count ($TaskCounts.Count * $models.Count)

    foreach ($config in $configurations) {
        $tasks = $config.Tasks
        $model = $config.Model

        # Unique identifier for this JVM execution
        $runId = [Guid]::NewGuid().ToString("N")

        Write-Host ""
        Write-Host "Run $rep | $Workload | $model | tasks=$tasks"

        # Start a fresh JVM
        $output = & java `
            --enable-native-access=ALL-UNNAMED `
            -cp $classpath `
            MainKt `
            $Workload $model $tasks $WorkerCount `
            $Warmups $Measurements 2>&1

        if ($LASTEXITCODE -ne 0) {
            $output | ForEach-Object { Write-Host $_ }
            throw "Benchmark failed: $model, tasks=$tasks"
        }

        # Extract machine-readable result
        $dataLine = $output |
            Where-Object { $_.ToString() -match "^BENCHMARK_DATA," } |
            Select-Object -Last 1

        if (-not $dataLine) {
            throw "No BENCHMARK_DATA found in output"
        }

        $fields = $dataLine.ToString().Split(",")

        if ($fields.Count -ne 10) {
            throw "Invalid BENCHMARK_DATA format"
        }

        # Validate returned configuration
        if ($fields[0] -ne "BENCHMARK_DATA" -or
            $fields[1] -ne $Workload -or
            $fields[2] -ne $model -or
            [int]$fields[3] -ne $tasks -or
            [int]$fields[4] -ne $WorkerCount -or
            [int]$fields[5] -ne $Warmups -or
            [int]$fields[6] -ne $Measurements) {
            throw "Returned benchmark configuration does not match"
        }

        $initialBytes = [long]$fields[7]
        $peakBytes = [long]$fields[8]
        if ($initialBytes -le 0 -or $peakBytes -lt $initialBytes) {
            throw "Invalid memory measurements: $model, tasks=$tasks"
        }

        # The final field contains all individual times
        # BENCHMARK_DATA has 10 comma-separated fields:
        # marker, workload, model, tasks, workers,
        # warmups, measurements, initial, peak, times
        $times = @($fields[9].Split(";"))

        if ($times.Count -ne $Measurements) {
            throw "Unexpected number of timing measurements"
        }

        # Validate every timing before writing CSV files
        foreach ($time in $times) {
            $parsedTime = [double]::Parse(
                $time.Trim(),
                [System.Globalization.CultureInfo]::InvariantCulture
            )

            if ([double]::IsNaN($parsedTime) -or
                [double]::IsInfinity($parsedTime) -or
                $parsedTime -le 0) {
                throw "Invalid timing measurement: $time"
            }
        }

        # Memory: one record per JVM
        $memoryRow = [PSCustomObject]@{
            runId = $runId
            workload = $Workload
            model = $model
            taskCount = $tasks
            workerCount = $WorkerCount
            warmupIterations = $Warmups
            measurementIterations = $Measurements
            repetition = $rep
            initialBytes = $initialBytes
            peakBytes = $peakBytes
            increaseBytes = $peakBytes - $initialBytes
        }

        Add-CsvRow -Row $memoryRow -Path $memoryPath

        # Timings: one record per measured iteration
        for ($i = 0; $i -lt $times.Count; $i++) {
            $timeValue = $times[$i].Trim()

            # Validate decimal using invariant culture
            $parsedTime = [double]::Parse(
                $timeValue,
                [System.Globalization.CultureInfo]::InvariantCulture
            )

            $timingRow = [PSCustomObject]@{
                runId = $runId
                workload = $Workload
                model = $model
                taskCount = $tasks
                workerCount = $WorkerCount
                warmupIterations = $Warmups
                measurementIterations = $Measurements
                repetition = $rep
                iteration = $i + 1
                timeMs = $timeValue
            }

            Add-CsvRow -Row $timingRow -Path $timingsPath
        }

        Write-Host "  Measurements: $($times.Count)"
        Write-Host "  Peak: $([math]::Round($peakBytes / 1MB, 2)) MiB"
    }
}

Write-Host ""
Write-Host "=== CAMPAIGN COMPLETED ===" -ForegroundColor Green
Write-Host "Timings: $timingsPath"
Write-Host "Memory:  $memoryPath"

Set-Content `
    -Path (Join-Path $campaignDir "COMPLETED.txt") `
    -Value "Campaign completed successfully." `
    -Encoding UTF8