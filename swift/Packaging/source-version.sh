#!/usr/bin/env bash
# source-version.sh — print the version string a build of this checkout carries.
#
#   ./Packaging/source-version.sh [REPO_DIR [INFO_PLIST]]
#
# build-app.sh writes it into the bundle as TacetVersion, where `tacet --version`
# and both installers' --doctor read it (DRY-2067).
#
# - A build from a release tag prints that tag's version, `0.1.5`, the same as
#   CFBundleShortVersionString, so release assets stay clean.
# - A build past a tag prints what `git describe` says, `0.1.4-6-g6bac170`, plus
#   `-dirty` when tracked files have uncommitted changes. Without this a build of
#   main read as the release it follows, and "is this Mac on the release or a
#   dev build?" had no answer short of comparing signatures.
# - With no git or no tags, as in CI's shallow checkout, it prints the plist's
#   version: the old behaviour, and still a valid answer.
#
# Kept to bash 3.2, like build-app.sh, which runs under macOS's /bin/bash.
set -euo pipefail

PKG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${1:-${PKG_DIR}/..}"
PLIST="${2:-${PKG_DIR}/Info.plist}"

described="$(git -C "${REPO_DIR}" describe --tags --match 'v[0-9]*' --dirty 2>/dev/null || true)"
if [[ -n "${described}" ]]; then
    printf '%s\n' "${described#v}"
else
    /usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "${PLIST}"
fi
