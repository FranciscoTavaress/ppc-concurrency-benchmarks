# Regression checks use only a new temporary Git fixture, never real project data.
$ErrorActionPreference = 'Stop'
$fixture = Join-Path ([System.IO.Path]::GetTempPath()) ('ppc-clean-test-' + [guid]::NewGuid().ToString('N'))
$junction = Join-Path $fixture 'analysis\output\redirect'
function Assert-True($Condition, [string]$Message) {
    if (-not $Condition) { throw "FAILED: $Message" }
}
try {
    New-Item -ItemType Directory -Path $fixture | Out-Null
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot '..\clean-results.ps1') -Destination $fixture
    & git -C $fixture init --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Cannot initialise temporary Git fixture' }
    & (Join-Path $fixture 'clean-results.ps1') -AllGenerated -Confirm:$false
    $paths = @('results\definitive\original\timings.csv', 'results\exploratory\local\timings.csv',
        'analysis\output\tracked.csv', 'analysis\output\local\summary.csv',
        'analysis\output\local\plot.png', 'analysis\output\notes.txt', 'results\exploratory\local\notes.txt', 'results\exploratory\local\source.ps1', 'paper\main.pdf',
        'paper\figures\cpu-speedup.pdf', 'src\example.kt', 'outside\sentinel.csv')
    foreach ($path in $paths) {
        $fullPath = Join-Path $fixture $path
        New-Item -ItemType Directory -Path (Split-Path $fullPath) -Force | Out-Null
        Set-Content -LiteralPath $fullPath -Value 'fixture'
    }
    & git -C $fixture add -- analysis/output/tracked.csv results/definitive paper src
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage fixture reference files' }
    # A modified tracked output must still be retained.
    Add-Content -LiteralPath (Join-Path $fixture 'analysis\output\tracked.csv') -Value 'modified'
    $script = Join-Path $fixture 'clean-results.ps1'
    $rejected = $false
    try { & $script } catch { $rejected = $true }
    Assert-True $rejected 'cleanup requires an explicit scope'
    & $script -AllGenerated -WhatIf
    foreach ($path in $paths) { Assert-True (Test-Path -LiteralPath (Join-Path $fixture $path)) "WhatIf preserves $path" }
    & $script -Exploratory -Confirm:$false
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $fixture 'results\exploratory\local\timings.csv'))) 'exploratory cleanup removes only the local file'
    Assert-True (Test-Path -LiteralPath (Join-Path $fixture 'analysis\output\local\summary.csv')) 'exploratory cleanup leaves analysis alone'
    & $script -Analysis -Confirm:$false
    foreach ($path in @('analysis\output\local\summary.csv', 'analysis\output\local\plot.png')) {
        Assert-True (-not (Test-Path -LiteralPath (Join-Path $fixture $path))) "analysis removes $path"
    }
    foreach ($path in @('analysis\output\tracked.csv', 'analysis\output\notes.txt', 'results\exploratory\local\notes.txt', 'results\exploratory\local\source.ps1',
        'results\definitive\original\timings.csv', 'paper\main.pdf', 'paper\figures\cpu-speedup.pdf', 'src\example.kt')) {
        Assert-True (Test-Path -LiteralPath (Join-Path $fixture $path)) "protected path remains: $path"
    }
    New-Item -ItemType Junction -Path $junction -Target (Join-Path $fixture 'outside') | Out-Null
    $rejected = $false
    try { & $script -Analysis -Confirm:$false } catch { $rejected = $true }
    Assert-True $rejected 'junctions are rejected'
    Assert-True (Test-Path -LiteralPath (Join-Path $fixture 'outside\sentinel.csv')) 'junction target is untouched'
    [System.IO.Directory]::Delete($junction)
    Write-Host "PASS: cleanup scope, WhatIf, tracked/modified references, protected trees, junctions, missing directories (PowerShell $($PSVersionTable.PSVersion))."
}
finally {
    if (Test-Path -LiteralPath $junction) { [System.IO.Directory]::Delete($junction) }
    $tempRoot = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath()).TrimEnd('\') + '\'
    $resolvedFixture = [System.IO.Path]::GetFullPath($fixture)
    if ($resolvedFixture.StartsWith($tempRoot, [System.StringComparison]::OrdinalIgnoreCase) -and
        (Split-Path $resolvedFixture -Leaf) -match '^ppc-clean-test-[0-9a-f]{32}$') {
        Remove-Item -LiteralPath $resolvedFixture -Recurse -Force
    }
}
