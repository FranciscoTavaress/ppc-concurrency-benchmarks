# Run the existing HTTP server in the foreground; Ctrl+C stops its JVM.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'scripts\benchmark-runtime.ps1')
$runtime = Initialize-BenchmarkRuntime -RepositoryRoot $PSScriptRoot
Write-Host 'Starting http://127.0.0.1:8080/work. Wait for the server running message; press Ctrl+C to stop.' -ForegroundColor Cyan
& $runtime.Java --enable-native-access=ALL-UNNAMED -cp $runtime.Classpath ServerMainKt
if ($LASTEXITCODE -ne 0) {
    throw "HTTP server exited with code $LASTEXITCODE. Check the error above, including whether port 8080 is already in use."
}
