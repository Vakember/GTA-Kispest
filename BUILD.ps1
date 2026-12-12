#Requires -Version 7.2
[CmdletBinding()]
param([string] $EngineRoot, [string] $Map = '/Engine/Maps/Entry',
      [string] $Output = (Join-Path $PSScriptRoot 'BuildOutput'),
      [ValidateSet('Development', 'Shipping')][string] $Configuration = 'Development')
. (Join-Path $PSScriptRoot 'Tools/Common.ps1')
$engine = Get-KispestEngine $EngineRoot
$null = Get-KispestToolchain
Invoke-Checked (Join-Path $engine 'Engine/Build/BatchFiles/RunUAT.bat') @(
    'BuildCookRun', "-project=$UnrealProject", '-nop4', '-unattended', '-platform=Win64',
    "-clientconfig=$Configuration", "-map=$Map", '-build', '-cook', '-stage', '-pak', '-package',
    '-archive', "-archivedirectory=$Output", '-utf8output'
)
