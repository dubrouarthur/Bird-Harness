#!/bin/sh
# Bird Harness for Linux, macOS and WSL. No sudo, profile edits or Docker pulls.
# Release binaries are built from the immutable, checksum-verified source revision.
version=0.2.1
revision=01f9058a59e8dc7a8b9429b91bc5217e38941e11
archive_sha256=b76e41f49c7f6aa3be72d02c15ec9ca6ac6b7f6a306d98e724a9ad79c1e3fbbd

fail() { printf 'Bird installer: %s\n' "$*" >&2; exit 1; }

download() {
    curl -qfsSL --proto '=https' --proto-redir '=https' --connect-timeout 15 \
        --retry 2 --max-time 180 "$1" -o "$2" || fail "Could not download $1"
    if command -v sha256sum >/dev/null; then
        digest=$(sha256sum <"$2")
    elif command -v shasum >/dev/null; then
        digest=$(shasum -a 256 <"$2")
    else
        fail 'Install sha256sum or shasum to verify downloads.'
    fi
    [ "${digest%% *}" = "$3" ] || fail "SHA-256 mismatch for $1. Stopped before installation."
}

get_uv() {
    if command -v uv >/dev/null; then uv=$(command -v uv); return; fi
    printf '%s\n' 'Downloading a temporary copy of uv…'
    case "$(uname -s)-$(uname -m)" in
        Linux-x86_64) target=x86_64-unknown-linux-musl
            sum=b0e4530c1fed09720d7eb703703047f097fe23d6b266945a98422f0a0e5c74b4 ;;
        Linux-aarch64|Linux-arm64) target=aarch64-unknown-linux-musl
            sum=84675e9f81c7ec45b11761db4e1f047c64e772d96a7d99201507a10279f7f835 ;;
        Darwin-x86_64) target=x86_64-apple-darwin
            sum=8a755971dbf0b394cb61607c3d21e81affd62a22cfd306351eb518be7a3f0a89 ;;
        Darwin-arm64) target=aarch64-apple-darwin
            sum=737e1c2c4f97577aa7764141846e27de915eebb3b2a0f467451089a64824d2f7 ;;
        *) fail 'Install uv from https://docs.astral.sh/uv/ and run this installer again.' ;;
    esac
    download "https://github.com/astral-sh/uv/releases/download/0.9.9/uv-$target.tar.gz" "$tmp/uv.tgz" "$sum"
    tar -xzf "$tmp/uv.tgz" -C "$tmp" "uv-$target/uv" || fail 'Could not extract uv. Check tar and disk space.'
    uv="$tmp/uv-$target/uv"
}

cleanup() {
    [ -z "$tmp" ] || rm -rf "$tmp"
    [ -z "$stage" ] || [ "$(readlink "$root/current" || :)" = "$stage" ] || rm -rf "$stage"
}

install_bird() {
    command -v curl >/dev/null || fail 'Install curl and try again.'
    tmp=$(mktemp -d "$root/download.XXXXXXXX")
    archive="$tmp/bird_harness-$version.tar.gz"
    printf 'Installing Bird %s…\n' "$version"
    download "https://codeload.github.com/dubrouarthur/Bird-Harness/tar.gz/$revision" "$archive" "$archive_sha256"
    get_uv
    stage=$(mktemp -d "$root/release.$version.XXXXXXXX")
    export UV_NO_CONFIG=true UV_CACHE_DIR="$tmp/cache" UV_LINK_MODE=copy
    export UV_PYTHON_INSTALL_DIR="$root/python" UV_PYTHON_BIN_DIR="$root/python-bin"
    "$uv" venv --quiet --python '>=3.12,<3.15' "$stage" ||
        fail 'Could not prepare Python. Install Python 3.12–3.14 and try again.'
    "$uv" pip install --quiet --python "$stage/bin/python" "$archive" ||
        fail 'Could not install Bird. Check PyPI connectivity and disk space.'
    [ "$("$stage/bin/bird" --version)" = "bird $version" ] &&
        "$stage/bin/bird-check" --help >/dev/null &&
        "$stage/bin/bird" demo >/dev/null ||
        fail 'The new installation failed its offline checks.'
    printf '%s\n' "$archive_sha256" >"$stage/.bird-archive"
    # Preserve the running install until its replacement has passed the offline demo.
    ln -s "$stage" "$tmp/next"
    "$stage/bin/python" -IB -c 'import os,sys; os.replace(*sys.argv[1:])' "$tmp/next" "$root/current"
    stage=
}

main() {
    set -eu
    umask 077
    case "${HOME-}" in /*) ;; *) fail 'HOME must be an absolute path.' ;; esac
    [ "$#" = 0 ] || fail 'Run sh install.sh without arguments.'
    unset HF_TOKEN BIRD_API_KEY PYTHONPATH PYTHONHOME VIRTUAL_ENV CONDA_PREFIX
    unset UV_TARGET UV_PREFIX UV_PROJECT_ENVIRONMENT UV_PYTHON UV_PYTHON_PREFERENCE UV_SYSTEM_PYTHON
    export PYTHONNOUSERSITE=1
    root="$HOME/.local/share/bird-harness"
    bin="$HOME/.local/bin"
    mkdir -p "$root" "$bin"
    cd "$root"
    tmp= stage=
    trap cleanup EXIT
    trap 'exit 1' HUP INT TERM
    for name in bird bird-check; do
        if [ -e "$bin/$name" ] || [ -L "$bin/$name" ]; then
            [ "$(readlink "$bin/$name" || :)" = "$root/current/bin/$name" ] ||
                fail "~/.local/bin/$name exists. Keep it or move it before installing Bird."
        fi
    done
    if [ -e "$root/current" ] || [ -L "$root/current" ]; then
        case "$(readlink "$root/current" || :)" in
            "$root"/release.*) ;;
            *) fail 'Unexpected file in ~/.local/share/bird-harness/current.' ;;
        esac
    fi
    if [ -f current/.bird-archive ] && [ "$(cat current/.bird-archive)" = "$archive_sha256" ] &&
        [ "$(current/bin/bird --version 2>/dev/null || :)" = "bird $version" ] &&
        current/bin/bird-check --help >/dev/null 2>&1 && current/bin/bird demo >/dev/null 2>&1; then
        printf 'Bird %s is already installed.\n' "$version"
    else
        install_bird
    fi
    for name in bird bird-check; do
        [ -L "$bin/$name" ] || ln -s "$root/current/bin/$name" "$bin/$name"
    done
    printf 'Bird %s passed its offline demo.\n' "$version"
    if [ "$(command -v bird || :)" != "$bin/bird" ]; then
        printf '%s\n' 'Use Bird in this terminal:' '  export PATH="$HOME/.local/bin:$PATH"' \
            'Or run it directly: "$HOME/.local/bin/bird" demo'
    fi
    printf '%s\n' '  bird demo    Try it offline without a key'
    if ! command -v docker >/dev/null; then
        printf '%s\n' 'Docker is missing. Install Docker before running model tasks.'
    fi
    printf '%s\n' '  bird doctor  Check Docker and local settings' '  bird         Start a conversation (inference may cost money)'
}

# A truncated download must never run a partial installer.
main "$@"
