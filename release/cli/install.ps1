# Install brasili on Windows, for the current user, without admin rights.
#
#   irm https://raw.githubusercontent.com/brasil-interface/brasil-interface/main/release/cli/install.ps1 | iex
#   $env:BRASILI_VERSION = '1.0.0'; irm .../install.ps1 | iex      # a pinned version
#
# Without a version it installs the newest rust-cli-v<X.Y.Z> release, whatever else the repository releases. It reads
# the release list 100 releases a page until it finds one, and skips drafts and pre-releases.
# BRASILI_INSTALL_DIR sets the folder (default %LOCALAPPDATA%\Programs\brasili). BRASILI_DOWNLOAD_URL and
# BRASILI_RELEASES_API replace the GitHub URLs, for a mirror or a local test; BRASILI_RELEASES_API is the list URL
# without its query. The archive must match its line in the release's SHA256SUMS. It runs in its own scope, so the
# caller's session keeps its preferences and variables.
& {
  $ErrorActionPreference = 'Stop'
  $ProgressPreference = 'SilentlyContinue'
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

  $version = $env:BRASILI_VERSION
  $dir = if ($env:BRASILI_INSTALL_DIR) { $env:BRASILI_INSTALL_DIR } else { Join-Path $env:LOCALAPPDATA 'Programs\brasili' }
  $releases = if ($env:BRASILI_DOWNLOAD_URL) { $env:BRASILI_DOWNLOAD_URL } else { 'https://github.com/brasil-interface/brasil-interface/releases' }
  $api = if ($env:BRASILI_RELEASES_API) { $env:BRASILI_RELEASES_API } else { 'https://api.github.com/repos/brasil-interface/brasil-interface/releases' }
  $semver = '(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'

  if (-not $version) {
    $pin = "Set BRASILI_VERSION (for example '1.0.0') to skip this lookup."
    $page = 1
    do {
      try {
        $list = Invoke-RestMethod "${api}?per_page=100&page=$page" -UseBasicParsing
      } catch {
        $code = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
        if ($code -eq 403 -or $code -eq 429) { throw "brasili: GitHub API rate limit reached (60 requests an hour per IP without a token). $pin" }
        if ($code -eq 0) { throw "brasili: could not reach $api. $pin" }
        throw "brasili: GitHub API answered HTTP $code. $pin"
      }
      $tag = $list | Where-Object { $_.tag_name -cmatch "^rust-cli-v$semver\z" -and -not $_.draft -and -not $_.prerelease } | Select-Object -First 1
      # GitHub gives 100 releases a page, so a shorter page is the last one.
      $count = ($list | Measure-Object).Count
      $page++
    } until ($tag -or $count -lt 100)
    if (-not $tag) { throw "brasili: found no brasili release. $pin" }
    $version = $tag.tag_name.Substring('rust-cli-v'.Length)
  }
  $version = $version -creplace '^v', ''
  if ($version -cnotmatch "^$semver\z") { throw "brasili: $version is not X.Y.Z, for example 1.0.0" }
  $url = "$releases/download/rust-cli-v$version"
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
    Write-Host "Installed brasili $version to $dir\brasili.exe"
  } finally {
    Remove-Item $tmp -Recurse -Force
  }

  $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
  if (($userPath -split ';') -notcontains $dir) {
    [Environment]::SetEnvironmentVariable('Path', ((@($userPath, $dir) | Where-Object { $_ }) -join ';'), 'User')
    $env:Path = "$env:Path;$dir"
    Write-Host "Added $dir to your user PATH. Open a new terminal to use brasili."
  }
}
