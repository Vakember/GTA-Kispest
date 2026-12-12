#Requires -Version 7.2
[CmdletBinding()]
param([string] $EngineRoot, [switch] $Game, [string] $Map)
. (Join-Path $PSScriptRoot 'Tools/Common.ps1')
$engine = Get-KispestEngine $EngineRoot
Build-Editor $engine
$launchArgs = @($UnrealProject)
if ($Map) { $launchArgs += $Map }
if ($Game) { $launchArgs += '-game' }
Invoke-Checked (Join-Path $engine 'Engine/Binaries/Win64/UnrealEditor.exe') $launchArgs
