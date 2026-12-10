#!/bin/bash
# Makes both Mac downloads: signed, and notarized by Apple if you add notarytool's sign-in options.
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Usage: MAC_SIGN_IDENTITY='Developer ID Application: …' bash macos/release.sh APP OUTPUT_DIR [--keychain-profile PROFILE]" >&2
  exit 2
fi
: "${MAC_SIGN_IDENTITY:?Set MAC_SIGN_IDENTITY to your Developer ID Application identity}"
source_app=$1
mkdir -p "$2"
output=$(cd "$2" && pwd)
shift 2
scripts=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d "$output/.mac-release.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
app="$work/Burrowbay.app"
dmg="$work/Burrowbay-Mac.dmg"
zip="$work/Burrowbay-Mac.zip"

notarize() {
  local file=$1 id
  shift
  xcrun notarytool submit "$file" "$@" --wait --output-format plist > "$work/result.plist"
  id=$(plutil -extract id raw -o - "$work/result.plist")
  if [[ $(plutil -extract status raw -o - "$work/result.plist") != Accepted ]]; then
    xcrun notarytool log "$id" "$@" >&2 || true
    return 1
  fi
}

ditto "$source_app" "$app"
python3 "$scripts/sign_app.py" "$app" "$MAC_SIGN_IDENTITY"
if [[ $# -gt 0 ]]; then
  ditto -c -k --keepParent "$app" "$work/game.zip"
  notarize "$work/game.zip" "$@"
  xcrun stapler staple "$app"
fi
ditto -c -k --sequesterRsrc --keepParent "$app" "$zip"
uv run --script "$scripts/installer.py" "$app" "$dmg"
codesign --force --timestamp --identifier com.lotnine.burrowbay.dmg --sign "$MAC_SIGN_IDENTITY" "$dmg"
if [[ $# -gt 0 ]]; then
  notarize "$dmg" "$@"
  xcrun stapler staple "$dmg"
  spctl --assess --type open --context context:primary-signature --verbose=2 "$dmg"
else
  echo "Signed, but not notarized. Macs will warn people the first time they open it."
fi
codesign --verify --strict "$dmg"
mv -f "$zip" "$dmg" "$output/"
echo "Mac downloads are ready in $output"
