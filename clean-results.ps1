# Only untracked generated files in the two fixed output trees are eligible.
[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = 'High')]
param(
    [switch]$Exploratory,
    [switch]$Analysis,
    [switch]$AllGenerated
)
$ErrorActionPreference = 'Stop'
if (-not ($Exploratory -or $Analysis -or $AllGenerated)) {
    throw 'Select -Exploratory, -Analysis, or -AllGenerated. Add -WhatIf to preview.'
}
$repositoryRoot = [System.IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\')
$targets = @()
if ($Exploratory -or $AllGenerated) { $targets += 'results\exploratory' }
if ($Analysis -or $AllGenerated) { $targets += 'analysis\output' }

$gitRoot = & git -C $repositoryRoot rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0 -or [System.IO.Path]::GetFullPath($gitRoot).TrimEnd('\') -ne $repositoryRoot) {
    throw 'Cleanup must run from the root of its own Git working tree.'
}

# Git is required so tracked scientific/reference outputs are always preserved.
$trackedPaths = @(& git -C $repositoryRoot -c core.quotepath=false ls-files -- results/exploratory analysis/output)
if ($LASTEXITCODE -ne 0) { throw 'Cannot determine Git-tracked files; cleanup cancelled.' }
$tracked = @{}
foreach ($path in $trackedPaths) { $tracked[$path.Replace('/', '\')] = $true }
$files = @()
$directories = @()
$preserved = 0
foreach ($relativeTarget in $targets) {
    $target = [System.IO.Path]::GetFullPath((Join-Path $repositoryRoot $relativeTarget))
    if (-not $target.StartsWith($repositoryRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Unsafe cleanup target: $target"
    }
    # Reject junctions/symlinks in any ancestor, including the repository itself.
    $ancestor = $target
    while ($ancestor) {
        if (Test-Path -LiteralPath $ancestor) {
            if ((Get-Item -LiteralPath $ancestor -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
                throw "Cleanup refuses reparse points: $ancestor"
            }
        }
        $ancestor = [System.IO.Path]::GetDirectoryName($ancestor)
    }
    if (-not (Test-Path -LiteralPath $target -PathType Container)) { continue }
    $pending = New-Object 'System.Collections.Generic.Stack[string]'
    $pending.Push($target)
    while ($pending.Count -gt 0) {
        $directory = $pending.Pop()
        foreach ($item in Get-ChildItem -LiteralPath $directory -Force) {
            if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
                throw "Cleanup refuses reparse points: $($item.FullName)"
            }
            if ($item.PSIsContainer) {
                $pending.Push($item.FullName)
                $directories += $item.FullName
                continue
            }
            $relativePath = $item.FullName.Substring($repositoryRoot.Length + 1)
            if ($tracked.ContainsKey($relativePath)) { $preserved++; continue }
            # Leave unfamiliar files (notes, source, dependencies) untouched.
            if ($relativeTarget -eq 'results\exploratory' -and $item.Name -notin @('timings.csv', 'memory.csv', 'campaign.json', 'COMPLETED.txt')) { continue }
            # Analysis currently generates CSV summaries and PNG plots only.
            if ($relativeTarget -eq 'analysis\output' -and $item.Extension -notin @('.csv', '.png')) { continue }
            $files += $item.FullName
        }
    }
}
Write-Host "Preserving $preserved tracked files. Eligible generated files: $($files.Count)."
foreach ($file in $files) { Write-Host "  $file" }
if ($files.Count -eq 0) { return }
if ($PSCmdlet.ShouldProcess(($targets -join ', '), "Delete $($files.Count) untracked generated files and their empty subdirectories")) {
    foreach ($file in $files) { Remove-Item -LiteralPath $file -Force }
    foreach ($directory in ($directories | Sort-Object Length -Descending)) {
        if (-not (Get-ChildItem -LiteralPath $directory -Force | Select-Object -First 1)) {
            Remove-Item -LiteralPath $directory -Force
        }
    }
}
