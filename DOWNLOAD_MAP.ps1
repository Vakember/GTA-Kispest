#Requires -Version 7.2
[CmdletBinding()]
param([Parameter(Mandatory)][string] $Contact,
      [string] $Output = (Join-Path $PSScriptRoot 'Data/raw/kispest.json'),
      [string] $Endpoint = 'https://overpass-api.de/api/interpreter')
. (Join-Path $PSScriptRoot 'Tools/Common.ps1')
Invoke-MapPython @('download', '--contact', $Contact, '--out', $Output, '--endpoint', $Endpoint)
