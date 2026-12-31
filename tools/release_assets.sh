#!/usr/bin/env bash
# Use only existing, published releases. Never replace an attached asset.
set -euo pipefail

fail() { echo "$*" >&2; exit 1; }

[[ $RELEASE_TAG =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "Expected a tag like v0.4.0"
version=${RELEASE_TAG#v}
package="vaelchi-$version"

download() {
    local manifest name url hash
    manifest=$(curl -fsS --retry 3 "https://pypi.org/pypi/vaelchi/$version/json" |
        jq -er --arg version "$version" '
            select(.info.version == $version) | .urls[] |
            select(.yanked == false) | [.filename, .url, .digests.sha256] | @tsv')
    mkdir dist
    while IFS=$'\t' read -r name url hash; do
        [[ $name =~ ^[a-zA-Z0-9_.+-]+$ && $name == "$package"* ]] || fail "Invalid filename"
        [[ $url == https://files.pythonhosted.org/packages/* && $url == */"$name" ]] || fail "Unexpected PyPI URL"
        [[ $hash =~ ^[0-9a-f]{64}$ && ! -e dist/$name ]] || fail "Invalid PyPI entry for $name"
        curl -fsS --retry 3 "$url" > "dist/$name"
        echo "$hash  dist/$name" | sha256sum --check
    done <<< "$manifest"
}

# Check the full set before uploading, then verify the remote digests again.
check_assets() {
    local release file name digest remote
    release=$(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$RELEASE_TAG")
    jq -e --arg tag "$RELEASE_TAG" '.tag_name == $tag and .draft == false' \
        <<< "$release" >/dev/null || fail "Expected a published release for $RELEASE_TAG"
    missing=()
    for file in "${files[@]}"; do
        name=${file##*/}
        digest=$(sha256sum "$file")
        remote=$(jq -r --arg name "$name" '
            .assets[] | select(.name == $name) | [.state, .digest] | @tsv
        ' <<< "$release")
        if [[ -z $remote ]]; then
            missing+=("$file")
        elif [[ $remote != "uploaded"$'\t'"sha256:${digest%% *}" ]]; then
            fail "Conflicting or incomplete release asset: $name"
        fi
    done
}

attach() {
    shopt -s nullglob
    local -a wheels=(dist/"$package"-*.whl) files=(dist/*) missing=()
    [[ ${#wheels[@]} == 6 && ${#files[@]} == 7 && -f dist/$package.tar.gz ]] ||
        fail "Expected six wheels and one source archive for $RELEASE_TAG"
    check_assets
    if (( ${#missing[@]} )); then
        gh release upload "$RELEASE_TAG" "${missing[@]}"
        check_assets
        (( ${#missing[@]} == 0 )) || fail "Missing release assets after upload"
    fi
    echo "Verified all seven release assets for $RELEASE_TAG"
}

case "${1:-}" in
    download) download ;;
    attach) attach ;;
    *) fail "Usage: $0 download|attach" ;;
esac
