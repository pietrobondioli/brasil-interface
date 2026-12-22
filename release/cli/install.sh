#!/bin/sh
# Install brasili on Linux or macOS, for the current user, without sudo.
#
#   curl -fsSL https://github.com/brasil-interface/brasil-interface/releases/latest/download/install.sh | sh
#   curl -fsSL .../install.sh | sh -s -- 1.0.0      # a pinned version (or BRASILI_VERSION=1.0.0)
#
# BRASILI_INSTALL_DIR sets the folder (default ~/.local/bin). BRASILI_DOWNLOAD_URL replaces the GitHub
# releases URL, for a mirror or a local test. The archive must match its line in the release's SHA256SUMS.
set -eu

version=${1:-${BRASILI_VERSION:-}}
dir=${BRASILI_INSTALL_DIR:-$HOME/.local/bin}
releases=${BRASILI_DOWNLOAD_URL:-https://github.com/brasil-interface/brasil-interface/releases}

case "$(uname -s)-$(uname -m)" in
  Linux-x86_64 | Linux-amd64) target=x86_64-unknown-linux-musl ;;
  Linux-aarch64 | Linux-arm64) target=aarch64-unknown-linux-musl ;;
  Darwin-arm64) target=aarch64-apple-darwin ;;
  Darwin-x86_64) target=x86_64-apple-darwin ;;
  *)
    echo "brasili: no prebuilt binary for $(uname -s) $(uname -m). Try: cargo install brasili" >&2
    exit 1
    ;;
esac

if [ -n "$version" ]; then url=$releases/download/rust-cli-v${version#v}; else url=$releases/latest/download; fi
archive=brasili-$target.tar.gz
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

echo "Downloading $url/$archive"
curl -fsSL -o "$tmp/$archive" "$url/$archive"
curl -fsSL -o "$tmp/SHA256SUMS" "$url/SHA256SUMS"

cd "$tmp"
grep "  $archive\$" SHA256SUMS >sum || { echo "brasili: $archive is not in SHA256SUMS" >&2; exit 1; }
if command -v sha256sum >/dev/null 2>&1; then check="sha256sum -c"; else check="shasum -a 256 -c"; fi
$check sum >/dev/null || { echo "brasili: $archive does not match SHA256SUMS" >&2; exit 1; }
tar -xzf "$archive" brasili

mkdir -p "$dir"
mv brasili "$dir/brasili"
chmod 755 "$dir/brasili"
echo "Installed $dir/brasili"
case ":$PATH:" in
  *":$dir:"*) ;;
  *) echo "Add $dir to your PATH, for example: export PATH=\"$dir:\$PATH\"" ;;
esac
