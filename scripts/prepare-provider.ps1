param(
    [string]$ProviderDirectory = (Join-Path $PSScriptRoot "..\provider"),
    [string]$Version = "6.54.0"
)

$ErrorActionPreference = "Stop"
$providerRoot = (Resolve-Path $ProviderDirectory).Path
$source = Get-ChildItem -LiteralPath $providerRoot -Filter "terraform-provider-aws*$Version*windows_amd64*.zip" |
    Select-Object -First 1

if (-not $source) {
    throw "AWS provider $Version for windows_amd64 was not found in $providerRoot"
}

$mirrorDirectory = Join-Path $providerRoot "registry.terraform.io\hashicorp\aws\$Version\windows_amd64"
if (Test-Path -LiteralPath $mirrorDirectory) {
    Remove-Item -LiteralPath $mirrorDirectory -Recurse -Force
}
New-Item -ItemType Directory -Path $mirrorDirectory -Force | Out-Null
Expand-Archive -LiteralPath $source.FullName -DestinationPath $mirrorDirectory -Force

$configPath = Join-Path $providerRoot "terraform.rc"
$mirrorHclPath = $providerRoot.Replace("\", "/")
$config = @"
provider_installation {
  filesystem_mirror {
    path    = "$mirrorHclPath"
    include = ["registry.terraform.io/hashicorp/aws"]
  }
}
"@
$utf8WithoutBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($configPath, $config, $utf8WithoutBom)

Write-Output "TF_CLI_CONFIG_FILE=$configPath"
