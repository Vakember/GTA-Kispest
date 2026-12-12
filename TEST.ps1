#Requires -Version 7.2
[CmdletBinding()]
param([string] $EngineRoot, [switch] $Unreal, [switch] $MapsOnly)
. (Join-Path $PSScriptRoot 'Tools/Common.ps1')
$envBefore = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $ProjectRoot 'Tools'
    Invoke-Checked (Get-KispestPython) @('-m', 'unittest', 'discover', '-s', (Join-Path $ProjectRoot 'Tools/tests'), '-v')
}
finally { $env:PYTHONPATH = $envBefore }

if (-not $MapsOnly) {
    $installation = Get-KispestToolchain
    $environment = Join-Path $installation 'Common7/Tools/VsDevCmd.bat'
    $out = Join-Path $ProjectRoot 'Saved/PortableTests'
    $null = New-Item -ItemType Directory -Force -Path $out
    Push-Location $out
    try {
        $include = Join-Path $ProjectRoot 'Source/KispestCore/Public'
        $main = Join-Path $ProjectRoot 'Tests/simulation_tests.cpp'
        $source = Join-Path $ProjectRoot 'Source/KispestCore/Private/Simulation.cpp'
        Invoke-Checked 'cmd.exe' @('/d', '/c',
            "call `"$environment`" -arch=x64 -host_arch=x64 && cl /nologo /std:c++20 /EHsc /W4 /WX /utf-8 /I`"$include`" `"$main`" `"$source`" /Fe:simulation_tests.exe")
        Invoke-Checked (Join-Path $out 'simulation_tests.exe') @()
    }
    finally { Pop-Location }
}

if ($Unreal) {
    $engine = Get-KispestEngine $EngineRoot
    Build-Editor $engine
    $report = Join-Path $ProjectRoot "Saved/Automation/$([guid]::NewGuid().ToString())"
    Invoke-Checked (Join-Path $engine 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe') @(
        $UnrealProject, '-unattended', '-nop4', '-nosplash', '-NullRHI',
        '-ExecCmds=Automation RunTests Kispest', '-TestExit=Automation Test Queue Empty',
        "-ReportExportPath=$report"
    )
    $result = Get-Content -Raw -LiteralPath (Join-Path $report 'index.json') | ConvertFrom-Json
    if ($result.succeeded -lt 1 -or $result.failed -gt 0 -or $result.notRun -gt 0) {
        throw "Az Unreal tesztfutás nem teljesült. Jelentés: $report."
    }
}
