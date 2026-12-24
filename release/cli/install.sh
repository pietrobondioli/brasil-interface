#!/bin/sh
# Install brasili on Linux or macOS, for the current user, without sudo.
#
#   curl -fsSL https://raw.githubusercontent.com/brasil-interface/brasil-interface/main/release/cli/install.sh | sh
#   curl -fsSL .../install.sh | sh -s -- 1.0.0      # a pinned version (or BRASILI_VERSION=1.0.0)
#
# Without a version it installs the newest rust-cli-v<X.Y.Z> release, whatever else the repository releases. It reads
# the release list 100 releases a page until it finds one, and skips drafts and pre-releases.
# BRASILI_INSTALL_DIR sets the folder (default ~/.local/bin). BRASILI_DOWNLOAD_URL and BRASILI_RELEASES_API replace
# the GitHub URLs, for a mirror or a local test; BRASILI_RELEASES_API is the list URL without its query. The archive
# must match its line in the release's SHA256SUMS. Everything runs from main on the last line, so a download cut short
# runs nothing.
set -eu

semver='(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'

main() {
  version=${1:-${BRASILI_VERSION:-}}
  dir=${BRASILI_INSTALL_DIR:-$HOME/.local/bin}
  releases=${BRASILI_DOWNLOAD_URL:-https://github.com/brasil-interface/brasil-interface/releases}
  api=${BRASILI_RELEASES_API:-https://api.github.com/repos/brasil-interface/brasil-interface/releases}

  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64 | Linux-amd64) target=x86_64-unknown-linux-musl ;;
    Linux-aarch64 | Linux-arm64) target=aarch64-unknown-linux-musl ;;
    Darwin-arm64) target=aarch64-apple-darwin ;;
    Darwin-x86_64) target=x86_64-apple-darwin ;;
    *) fail "no prebuilt binary for $(uname -s) $(uname -m). Try: cargo install brasili" ;;
  esac

  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT

  if [ -z "$version" ]; then
    pin="Pin a version to skip this lookup: sh -s -- 1.0.0"
    page=1
    while :; do
      code=$(curl -sSL -o "$tmp/releases.json" -w '%{http_code}' "$api?per_page=100&page=$page") || code=000
      case "$code" in
        200) ;;
        403 | 429) fail "GitHub API rate limit reached (60 requests an hour per IP without a token). $pin" ;;
        000) fail "could not reach $api. $pin" ;;
        *) fail "GitHub API answered HTTP $code. $pin" ;;
      esac
      version=$(newest_cli "$tmp/releases.json")
      [ -z "$version" ] || break
      # GitHub gives 100 releases a page, so a shorter page is the last one.
      [ "$(grep -o '"tag_name":' "$tmp/releases.json" | wc -l | tr -d ' ')" -eq 100 ] || break
      page=$((page + 1))
    done
    [ -n "$version" ] || fail "found no brasili release. $pin"
  fi
  version=${version#v}
  printf '%s\n' "$version" | grep -Eq "^$semver\$" || fail "$version is not X.Y.Z, for example 1.0.0"
  url=$releases/download/rust-cli-v$version
  archive=brasili-$target.tar.gz

  echo "Downloading $url/$archive"
  curl -fsSL -o "$tmp/$archive" "$url/$archive"
  curl -fsSL -o "$tmp/SHA256SUMS" "$url/SHA256SUMS"

  cd "$tmp"
  awk -v name="$archive" '$2 == name' SHA256SUMS > sum
  [ -s sum ] || fail "$archive is not in SHA256SUMS"
  if command -v sha256sum > /dev/null 2>&1; then check="sha256sum -c"; else check="shasum -a 256 -c"; fi
  $check sum > /dev/null || fail "$archive does not match SHA256SUMS"
  tar -xzf "$archive" brasili

  mkdir -p "$dir"
  mv brasili "$dir/brasili"
  chmod 755 "$dir/brasili"
  echo "Installed brasili $version to $dir/brasili"
  case ":$PATH:" in
    *":$dir:"*) ;;
    *) echo "Add $dir to your PATH, for example: export PATH=\"$dir:\$PATH\"" ;;
  esac
}

# Prints the version of the newest rust-cli-v<X.Y.Z> release in one page of the release list, or nothing. The grep keeps
# the three keys of each release, one per line, in any order: a key that repeats starts the next release.
newest_cli() {
  grep -oE '"(tag_name|draft|prerelease)": *("[^"]*"|true|false)' "$1" | awk '
    function close_release() {
      if (n == 3 && !draft && !pre && !best && tag ~ /^rust-cli-v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$/) {
        best = tag
      }
      split("", seen)
      n = 0
    }
    {
      key = $0; sub(/":.*/, "", key); sub(/^"/, "", key)
      val = $0; sub(/^[^:]*: */, "", val); gsub(/"/, "", val)
      if (key in seen) close_release()
      seen[key] = 1
      n++
      if (key == "tag_name") tag = val
      else if (key == "draft") draft = (val == "true")
      else pre = (val == "true")
    }
    END {
      close_release()
      sub(/^rust-cli-v/, "", best)
      if (best != "") print best
    }'
}

fail() {
  echo "brasili: $1" >&2
  exit 1
}

main "$@"
