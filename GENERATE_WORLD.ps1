#Requires -Version 7.2
[CmdletBinding()]
param([string] $Snapshot = (Join-Path $PSScriptRoot 'Data/raw/kispest.json'),
      [string] $Output = (Join-Path $PSScriptRoot 'Data/generated/kispest'),
      [string] $Scope, [ValidateRange(32,1024)][int] $TileSize = 256,
      [string] $OfficialBoundary, [string] $OfficialSource,
      [string] $Elevation, [string] $ElevationSource,
      [string] $Blender, [string] $EngineRoot,
      [string] $Map = '/Game/Maps/KispestSample',
      [switch] $Fixture, [switch] $ExportFbx, [switch] $Import)
. (Join-Path $PSScriptRoot 'Tools/Common.ps1')
if ($Fixture) {
    $Snapshot = Join-Path $ProjectRoot 'Data/raw/fixture.json'
    Invoke-Checked (Get-KispestPython) @((Join-Path $ProjectRoot 'Tools/tests/fixture.py'), $Snapshot)
}
$arguments = @('build', '--snapshot', $Snapshot, '--out', $Output, '--tile-size', "$TileSize")
if ($Scope) { $arguments += "--scope=$Scope" }
if ($OfficialBoundary) { $arguments += @('--official', $OfficialBoundary) }
if ($OfficialSource) { $arguments += @('--official-source', $OfficialSource) }
if ($Elevation) { $arguments += @('--elevation', $Elevation) }
if ($ElevationSource) { $arguments += @('--elevation-source', $ElevationSource) }
Invoke-MapPython $arguments
if ($ExportFbx -or $Import) {
    $manifest = Join-Path $Output 'manifest.json'
    $destination = Join-Path $Output 'fbx'
    Invoke-Checked (Get-KispestBlender $Blender) @(
        '-b', '--factory-startup', '--python-exit-code', '1',
        '--python', (Join-Path $ProjectRoot 'Tools/blender_export.py'), '--', $manifest, $destination
    )
}
if ($Import) {
    $engine = Get-KispestEngine $EngineRoot
    $layout = Join-Path $Output 'layout.json'
    Invoke-MapPython @('layout', '--manifest', $manifest, '--out', $layout)
    Build-Editor $engine
    $previous = @($env:KISPEST_FBX_DIRECTORY, $env:KISPEST_LAYOUT, $env:KISPEST_MAP)
    try {
        $env:KISPEST_FBX_DIRECTORY = (Resolve-Path -LiteralPath $destination).Path
        $env:KISPEST_LAYOUT = (Resolve-Path -LiteralPath $layout).Path
        $env:KISPEST_MAP = $Map
        Invoke-Checked (Join-Path $engine 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe') @(
            $UnrealProject, '-run=pythonscript', "-script=`"$(Join-Path $ProjectRoot 'Tools/unreal_import.py')`"",
            '-unattended', '-nop4', '-UTF8Output'
        )
    }
    finally {
        $env:KISPEST_FBX_DIRECTORY, $env:KISPEST_LAYOUT, $env:KISPEST_MAP = $previous
    }
}
