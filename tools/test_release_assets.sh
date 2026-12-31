#!/usr/bin/env bash
# Exercise the release script with local PyPI and GitHub responses.
set -euo pipefail

script="$(cd "$(dirname "$0")" && pwd)/release_assets.sh"
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
cd "$sandbox"
export GITHUB_REPOSITORY=cacodcar/vaelchi RELEASE_TAG=v0.4.0
mkdir upstream assets
for name in vaelchi-0.4.0-cp{312,313}-test-{linux,windows,macos}.whl vaelchi-0.4.0.tar.gz; do
    echo "$name" > "upstream/$name"
done

# Only replace the network boundaries. Hashing, parsing and file I/O are real.
curl() {
    case "${!#}" in
        https://pypi.org/pypi/vaelchi/0.4.0/json) cat metadata.json ;;
        https://files.pythonhosted.org/packages/*) cat "upstream/$(basename "${!#}")" ;;
        *) return 1 ;;
    esac
}
gh() {
    case "$1 $2" in
        "api repos/cacodcar/vaelchi/releases/tags/v0.4.0")
            jq -n --slurpfile assets <(for file in assets/*; do
                [[ -f "$file" ]] || continue
                jq -n --arg name "${file##*/}" --arg hash "$(sha256sum "$file" | cut -d' ' -f1)" \
                    '{name:$name, digest:("sha256:" + $hash), state:"uploaded"}'
            done) '{tag_name:"v0.4.0", draft:false, assets:$assets}'
            ;;
        "release upload")
            [[ "$3" == v0.4.0 ]] || return 1
            shift 3
            for file; do
                [[ ! -e "assets/${file##*/}" ]] || return 1
                cp "$file" assets/
                if [[ ${corrupt_upload:-} == yes ]]; then
                    echo damaged >> "assets/${file##*/}"
                fi
            done
            ;;
        *) return 1 ;;
    esac
}
export -f curl gh

expect_failure() {
    if bash "$script" "$1" > result.log 2>&1; then
        echo "Unexpected success running $1" >&2
        exit 1
    fi
}

for file in upstream/*; do
    jq -n --arg name "${file##*/}" --arg hash "$(sha256sum "$file" | cut -d' ' -f1)" \
        '{filename:$name, url:("https://files.pythonhosted.org/packages/" + $name),
          digests:{sha256:$hash}, yanked:false}'
done | jq -s '{info:{version:"0.4.0"},urls:.}' > metadata.json

# Backfill must restore the published bytes and never accept a bad digest.
bash "$script" download
diff -r upstream dist
mv dist complete
echo corrupted >> upstream/vaelchi-0.4.0.tar.gz
expect_failure download
mv dist corrupted
mv complete dist

# A conflict anywhere must stop the entire upload before the first write.
cp upstream/vaelchi-0.4.0.tar.gz assets/
expect_failure attach
[[ $(find assets -type f | wc -l) == 1 ]]

# Resume an interrupted release. Existing matching files must never be sent.
cp dist/vaelchi-0.4.0.tar.gz assets/
bash "$script" attach
diff -r dist assets
bash "$script" attach
diff -r dist assets

# Reject partial builds and mismatched tags even when files are already online.
mv dist/vaelchi-0.4.0.tar.gz .
expect_failure attach
mv vaelchi-0.4.0.tar.gz dist/
RELEASE_TAG=v0.5.0 expect_failure attach

# A successful HTTP upload alone cannot prove that GitHub stored the right bytes.
mv assets previous
mkdir assets
corrupt_upload=yes expect_failure attach
[[ $(find assets -type f | wc -l) == 7 ]]
echo 'Release asset checks passed.'
