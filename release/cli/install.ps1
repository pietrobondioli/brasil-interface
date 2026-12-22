# Install brasili on Windows, for the current user, without admin rights.
#
#   irm https://github.com/brasil-interface/brasil-interface/releases/latest/download/install.ps1 | iex
#   $env:BRASILI_VERSION = '1.0.0'; irm .../install.ps1 | iex      # a pinned version
#
# BRASILI_INSTALL_DIR sets the folder (default %LOCALAPPDATA%\Programs\brasili). BRASILI_DOWNLOAD_URL replaces the
# GitHub releases URL, for a mirror or a local test. The archive must match its line in the release's SHA256SUMS.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$version = $env:BRASILI_VERSION
$dir = if ($env:BRASILI_INSTALL_DIR) { $env:BRASILI_INSTALL_DIR } else { Join-Path $env:LOCALAPPDATA 'Programs\brasili' }
$releases = if ($env:BRASILI_DOWNLOAD_URL) { $env:BRASILI_DOWNLOAD_URL } else { 'https://github.com/brasil-interface/brasil-interface/releases' }
$url = if ($version) { "$releases/download/rust-cli-v$($version.TrimStart('v'))" } else { "$releases/latest/download" }
$archive = 'brasili-x86_64-pc-windows-msvc.zip'
$tmp = Join-Path ([IO.Path]::GetTempPath()) ([IO.Path]::GetRandomFileName())
New-Item -ItemType Directory $tmp | Out-Null

try {
  Write-Host "Downloading $url/$archive"
  Invoke-WebRequest "$url/$archive" -OutFile "$tmp\$archive" -UseBasicParsing
  Invoke-WebRequest "$url/SHA256SUMS" -OutFile "$tmp\SHA256SUMS" -UseBasicParsing

  $line = Get-Content "$tmp\SHA256SUMS" | Where-Object { $_.EndsWith("  $archive") } | Select-Object -First 1
  if (-not $line) { throw "brasili: $archive is not in SHA256SUMS" }
  $actual = (Get-FileHash "$tmp\$archive" -Algorithm SHA256).Hash
  if ($actual -ne $line.Split(' ')[0]) { throw "brasili: $archive does not match SHA256SUMS" }

  Expand-Archive "$tmp\$archive" -DestinationPath "$tmp\x"
  New-Item -ItemType Directory $dir -Force | Out-Null
  Copy-Item "$tmp\x\brasili.exe" $dir -Force
  Write-Host "Installed $dir\brasili.exe"
} finally {
  Remove-Item $tmp -Recurse -Force
}

$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (($userPath -split ';') -notcontains $dir) {
  [Environment]::SetEnvironmentVariable('Path', ((@($userPath, $dir) | Where-Object { $_ }) -join ';'), 'User')
  $env:Path = "$env:Path;$dir"
  Write-Host "Added $dir to your user PATH. Open a new terminal to use brasili."
}
