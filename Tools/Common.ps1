Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$UnrealProject = Join-Path $ProjectRoot 'GTAKispest.uproject'

function Invoke-Checked {
    param([string] $File, [string[]] $ArgumentList)
    & $File @ArgumentList
    if ($LASTEXITCODE -ne 0) { throw "$File kilépési kódja $LASTEXITCODE." }
}

function Get-KispestPython {
    $relative = if ($IsWindows) { '.venv/Scripts/python.exe' } else { '.venv/bin/python' }
    $candidate = Join-Path $ProjectRoot $relative
    if (-not (Test-Path -LiteralPath $candidate)) { throw 'Előbb futtasd a SETUP.ps1 szkriptet.' }
    return $candidate
}

function Invoke-MapPython {
    param([string[]] $ArgumentList)
    $original = $env:PYTHONPATH
    try {
        $env:PYTHONPATH = Join-Path $ProjectRoot 'Tools'
        Invoke-Checked (Get-KispestPython) (@('-m', 'kispest_map') + $ArgumentList)
    }
    finally { $env:PYTHONPATH = $original }
}

function Get-KispestEngine {
    param([string] $Override)
    if (-not $IsWindows) { throw 'Az Unreal automatizáció Windows Win64 környezetet igényel.' }
    if (-not $Override) { $Override = $env:KISPEST_UE_ROOT }
    if (-not $Override) {
        $installed = Get-ItemProperty 'HKLM:\SOFTWARE\EpicGames\Unreal Engine\5.5' -ErrorAction SilentlyContinue
        if ($installed) { $Override = $installed.InstalledDirectory }
    }
    if (-not $Override) { $Override = Join-Path $env:ProgramFiles 'Epic Games/UE_5.5' }
    $versionPath = Join-Path $Override 'Engine/Build/Build.version'
    $editor = Join-Path $Override 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    if (-not (Test-Path -LiteralPath $versionPath) -or -not (Test-Path -LiteralPath $editor)) {
        throw 'Az Unreal Engine 5.5 nem érhető el. Add meg a -EngineRoot paramétert vagy a KISPEST_UE_ROOT értékét.'
    }
    $version = Get-Content -Raw -LiteralPath $versionPath | ConvertFrom-Json
    if ($version.MajorVersion -ne 5 -or $version.MinorVersion -ne 5) { throw 'A projekt célverziója Unreal Engine 5.5.' }
    return (Resolve-Path -LiteralPath $Override).Path
}

function Get-KispestToolchain {
    $finder = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
    if (-not (Test-Path -LiteralPath $finder)) { throw 'Visual Studio 2022 és MSVC x64 buildeszközök szükségesek.' }
    $installation = & $finder -latest -products '*' -version '[17.0,18.0)' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if (-not $installation) { throw 'Hiányzik a Visual Studio 2022 MSVC x64 komponense.' }
    $include = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits/10/Include'
    $sdk = Get-ChildItem -LiteralPath $include -Directory -ErrorAction SilentlyContinue | Where-Object {
        $_.Name -match '^10\.\d+\.\d+\.\d+$' -and [version]$_.Name -ge [version]'10.0.19041.0' -and
            (Test-Path (Join-Path $_.FullName 'um/Windows.h'))
    }
    if (-not $sdk) { throw 'Telepíts legalább 10.0.19041.0 verziójú Windows SDK-t.' }
    return $installation
}

function Get-KispestBlender {
    param([string] $Override)
    if (-not $Override) { $Override = $env:KISPEST_BLENDER }
    if (-not $Override) {
        $name = if ($IsWindows) { 'blender.exe' } else { 'blender' }
        $command = Get-Command $name -ErrorAction SilentlyContinue
        if ($command) { $Override = $command.Source }
    }
    if (-not $Override -and $IsWindows) { $Override = Join-Path $env:ProgramFiles 'Blender Foundation/Blender 4.3/blender.exe' }
    if (-not $Override -or -not (Test-Path -LiteralPath $Override -PathType Leaf)) {
        throw 'Blender 4.3+ szükséges. Add meg a -Blender paramétert vagy a KISPEST_BLENDER értékét.'
    }
    $line = & $Override --version | Select-Object -First 1
    if ($line -notmatch '^Blender (\d+\.\d+(?:\.\d+)?)' -or [version]$Matches[1] -lt [version]'4.3') {
        throw 'Blender 4.3 vagy újabb verzió szükséges.'
    }
    return (Resolve-Path -LiteralPath $Override).Path
}

function Build-Editor {
    param([string] $Engine)
    $null = Get-KispestToolchain
    Invoke-Checked (Join-Path $Engine 'Engine/Build/BatchFiles/Build.bat') @(
        'GTAKispestEditor', 'Win64', 'Development', "-Project=$UnrealProject", '-WaitMutex', '-NoHotReloadFromIDE'
    )
}
