#requires -Version 5.1
<#
    Starts the FPMS Django server against the isolated load-test database.

    Called by runner.py (hidden window) but can be used by hand:
        powershell -File load-testing\start_target.ps1 -ProjectRoot . -Port 8001

    The development .env is never edited: the overrides live only in this
    process environment. Uses Waitress when it is installed in the project
    venv, otherwise the threaded Django development server (documented in
    the report as a limit of the measurement).
#>
param(
    [Parameter(Mandatory = $true)][string]$ProjectRoot,
    [int]$Port = 8001,
    [string]$Database = 'fpms_load',
    [string]$PythonExe = ''
)

$ErrorActionPreference = 'Continue'
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
if (-not $PythonExe) {
    if ($env:FPMS_PYTHON) { $PythonExe = $env:FPMS_PYTHON }
    elseif (Test-Path (Join-Path $ProjectRoot '.venv\Scripts\python.exe')) {
        $PythonExe = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
    } else { $PythonExe = 'python' }
}

if (-not $Database.EndsWith('_load')) {
    Write-Error "refusing to serve a database that does not end with _load: $Database"
    exit 2
}

# Process-only overrides (settings.py uses os.environ.setdefault, so real
# environment variables win over the project .env).
$env:DB_NAME = $Database
$env:DEBUG = '0'
$env:ALLOWED_HOSTS = '127.0.0.1,localhost'
$env:HTTPS = '0'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUNBUFFERED = '1'
if (-not $env:SECRET_KEY) {
    $env:SECRET_KEY = 'loadtest-only-secret-key-do-not-use-in-production-0123456789'
}
Set-Location -LiteralPath $ProjectRoot

& $PythonExe -c "import waitress" 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "serving FPMS with Waitress on 127.0.0.1:$Port (db $Database)"
    & $PythonExe -c "from waitress import serve; from FPMS.wsgi import application; serve(application, host='127.0.0.1', port=$Port, threads=64)"
} else {
    Write-Host "serving FPMS with runserver on 127.0.0.1:$Port (db $Database)"
    & $PythonExe manage.py runserver "127.0.0.1:$Port" --noreload
}
exit $LASTEXITCODE
