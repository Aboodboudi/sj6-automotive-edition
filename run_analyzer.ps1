<#
.SYNOPSIS
    Windows launcher for the SJ6 Automotive Edition Phase 1A Read-Only Analyzer.
.DESCRIPTION
    Resolves a working Python 3.11+ interpreter (bypassing the broken Windows Store
    App Execution Alias stub under Microsoft\WindowsApps when present) and runs
    `python -m analyzer` with all forwarded arguments.
.EXAMPLE
    .\run_analyzer.ps1 --help
.EXAMPLE
    .\run_analyzer.ps1 probe --ip 192.168.1.254
.EXAMPLE
    .\run_analyzer.ps1 analyze-files --firmware-xml firmware.xml --commands-xml commands.xml
#>

$ErrorActionPreference = "Stop"

function Resolve-WorkingPython {
    $candidates = @(
        "$env:LOCALAPPDATA\Python\bin\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "C:\Python314\python.exe",
        "C:\Python313\python.exe",
        "C:\Python312\python.exe",
        "C:\Python311\python.exe"
    )

    foreach ($path in $candidates) {
        if ($path -and (Test-Path -LiteralPath $path)) {
            return $path
        }
    }

    # Fall back to PATH entries that are NOT the WindowsApps Store stub
    $pathMatches = Get-Command python -All -ErrorAction SilentlyContinue |
        Where-Object { $_.Source -notlike "*\WindowsApps\*" }
    if ($pathMatches) {
        return $pathMatches[0].Source
    }

    throw "No working Python 3.11+ executable was found. Install Python 3.11+ or disable the Microsoft Store App Execution Alias for python.exe."
}

$pythonExe = Resolve-WorkingPython
Push-Location -LiteralPath $PSScriptRoot
try {
    & $pythonExe -m analyzer @args
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
