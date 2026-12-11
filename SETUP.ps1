#Requires -Version 7.2
[CmdletBinding()]
param([string] $EngineRoot, [string] $Blender, [switch] $MapsOnly)
. (Join-Path $PSScriptRoot 'Tools/Common.ps1')

if ($IsWindows) {
    $launcher = Get-Command py.exe -ErrorAction Stop
    $initial = @('-3.12')
    $pythonPath = 'Scripts/python.exe'
}
else {
    $launcher = Get-Command python3 -ErrorAction Stop
    $initial = @()
    $pythonPath = 'bin/python'
}
Invoke-Checked $launcher.Source ($initial + @('-c', 'import sys; assert sys.version_info[:2] == (3, 12)'))
$target = Join-Path $ProjectRoot '.venv'
if (-not (Test-Path (Join-Path $target $pythonPath))) {
    Invoke-Checked $launcher.Source ($initial + @('-m', 'venv', $target))
}
$python = Get-KispestPython
Invoke-Checked $python @('-c', 'import sys; assert sys.version_info[:2] == (3, 12)')
Invoke-Checked $python @('-m', 'pip', 'install', '-r', (Join-Path $ProjectRoot 'Tools/requirements.txt'))
if (-not $MapsOnly) {
    Write-Host "Unreal Engine: $(Get-KispestEngine $EngineRoot)"
    Write-Host "Blender: $(Get-KispestBlender $Blender)"
    Write-Host "Visual Studio: $(Get-KispestToolchain)"
}
