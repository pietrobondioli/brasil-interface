#!/bin/sh
# Install brasili on Linux or macOS, for the current user, without sudo.
#
#   curl -fsSL https://raw.githubusercontent.com/brasil-interface/brasil-interface/main/release/cli/install.sh | sh
#   curl -fsSL .../install.sh | sh -s -- 1.0.0      # a pinned version (or BRASILI_VERSION=1.0.0)
#
# Without a version it installs the newest rust-cli-v<x.y.z> release, whatever else the repository releases.
# BRASILI_INSTALL_DIR sets the folder (default ~/.local/bin). BRASILI_DOWNLOAD_URL and BRASILI_RELEASES_API replace
# the GitHub URLs, for a mirror or a local test. The archive must match its line in the release's SHA256SUMS.
# Everything runs from main on the last line, so a download cut short runs nothing.
set -eu

main() {
  version=${1:-${BRASILI_VERSION:-}}
  dir=${BRASILI_INSTALL_DIR:-$HOME/.local/bin}
  releases=${BRASILI_DOWNLOAD_URL:-https://github.com/brasil-interface/brasil-interface/releases}
  api=${BRASILI_RELEASES_API:-https://api.github.com/repos/brasil-interface/brasil-interface/releases?per_page=100}

  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64 | Linux-amd64) target=x86_64-unknown-linux-musl ;;
    Linux-aarch64 | Linux-arm64) target=aarch64-unknown-linux-musl ;;
    Darwin-arm64) target=aarch64-apple-darwin ;;
    Darwin-x86_64) target=x86_64-apple-darwin ;;
    *) fail "no prebuilt binary for $(uname -s) $(uname -m). Try: cargo install brasili" ;;
  esac

  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT

  # The API lists releases newest first. Pre-releases (a version with -) are skipped.
  if [ -z "$version" ]; then
    pin="Pin a version to skip this lookup: sh -s -- 1.0.0"
    code=$(curl -sSL -o "$tmp/releases.json" -w '%{http_code}' "$api") || code=000
    case "$code" in
      200) ;;
      403 | 429) fail "GitHub API rate limit reached (60 requests an hour per IP without a token). $pin" ;;
      000) fail "could not reach $api. $pin" ;;
      *) fail "GitHub API answered HTTP $code. $pin" ;;
    esac
    version=$(grep -o '"tag_name": *"rust-cli-v[0-9.]*"' "$tmp/releases.json" | head -1 | sed 's/.*rust-cli-v//; s/"$//')
    [ -n "$version" ] || fail "found no brasili release. $pin"
  fi
  url=$releases/download/rust-cli-v${version#v}
  archive=brasili-$target.tar.gz

  echo "Downloading $url/$archive"
  curl -fsSL -o "$tmp/$archive" "$url/$archive"
  curl -fsSL -o "$tmp/SHA256SUMS" "$url/SHA256SUMS"

  cd "$tmp"
  grep "  $archive\$" SHA256SUMS > sum || fail "$archive is not in SHA256SUMS"
  if command -v sha256sum > /dev/null 2>&1; then check="sha256sum -c"; else check="shasum -a 256 -c"; fi
  $check sum > /dev/null || fail "$archive does not match SHA256SUMS"
  tar -xzf "$archive" brasili

  mkdir -p "$dir"
  mv brasili "$dir/brasili"
  chmod 755 "$dir/brasili"
  echo "Installed brasili ${version#v} to $dir/brasili"
  case ":$PATH:" in
    *":$dir:"*) ;;
    *) echo "Add $dir to your PATH, for example: export PATH=\"$dir:\$PATH\"" ;;
  esac
}

fail() {
  echo "brasili: $1" >&2
  exit 1
}

main "$@"
