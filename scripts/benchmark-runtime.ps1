# Shared by the campaign driver and HTTP server launcher (PowerShell 5.1+).
function Initialize-BenchmarkRuntime {
    param([Parameter(Mandatory = $true)][string]$RepositoryRoot)

    Push-Location -LiteralPath $RepositoryRoot
    try {
        Write-Host 'Preparing classes and the Gradle-selected Java 26 runtime...' -ForegroundColor Cyan
        & .\gradlew.bat writeMemoryClasspath --quiet | Out-Host
        if ($LASTEXITCODE -ne 0) {
            throw 'Gradle preparation failed. Check the Java used to launch Gradle and the dependency/toolchain download errors above.'
        }
        $classpath = (Get-Content -LiteralPath 'build\memory-classpath.txt' -Raw).Trim()
        $java = (Get-Content -LiteralPath 'build\java-executable.txt' -Raw).Trim()
        if ([string]::IsNullOrWhiteSpace($classpath) -or -not (Test-Path -LiteralPath $java -PathType Leaf)) {
            throw 'Gradle did not produce a valid runtime classpath and Java executable.'
        }
        Write-Host "Using Java 26: $java"
        return [pscustomobject]@{ Java = $java; Classpath = $classpath }
    }
    catch {
        throw "Cannot prepare the benchmark runtime: $($_.Exception.Message)"
    }
    finally {
        Pop-Location
    }
}
