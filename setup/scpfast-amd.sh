#!/usr/bin/env bash
set -euo pipefail

usage() {
    printf 'Usage: %s [--dry-run] [SSH_HOST [REMOTE_DIR]]\n' "${0##*/}"
    printf 'Defaults: SSH_HOST=amd, REMOTE_DIR=local-ai-hack-berlin under the remote home.\n'
}

die() {
    printf 'scpfast-amd: %s\n' "$1" >&2
    exit 1
}

preview=()
case ${1-} in
    --help|-h) usage; exit 0 ;;
    --dry-run|-n) preview=(--dry-run); shift ;;
esac

if (( $# > 2 )); then
    usage >&2
    exit 2
fi
host=${1-amd}
destination=${2-local-ai-hack-berlin}
[[ $host =~ ^([a-zA-Z0-9_][a-zA-Z0-9_.-]*@)?[a-zA-Z0-9_][a-zA-Z0-9_.-]*$ ]] || die 'Expected an SSH alias, hostname, or user@host.'
[[ -n $destination && $destination != :* ]] || die 'Expected a remote directory path.'
# Secluded rsync arguments bypass shell expansion, so handle the remote home here.
case $destination in
    '~') destination=. ;;
    '~/'*) destination=./${destination:2} ;;
esac

command -v git >/dev/null || die 'Git is required on the source machine.'
command -v rsync >/dev/null || die 'rsync is required on the source machine.'
command -v ssh >/dev/null || die 'OpenSSH is required on the source machine.'

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
manifest=$(mktemp)
trap 'rm -f -- "$manifest"' EXIT

# Select files individually so a directory entry cannot pull in ignored contents.
# A tracked directory can also have been replaced by a symlink in the working tree.
if ! git ls-files -z --cached --others --exclude-standard |
    while IFS= read -r -d '' path; do
        [[ -f $path || -L $path ]] || continue
        parent=$path
        while [[ $parent == */* ]]; do
            parent=${parent%/*}
            [[ ! -L $parent ]] || continue 2
        done
        printf '%s\0' "$path" || exit
    done > "$manifest"; then
    die 'Could not list working-tree files.'
fi

ssh_command='ssh -T -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=10 -o ServerAliveCountMax=3'
# rsync negotiates zstd when both peers support it. Use a separate partial directory
# so an interrupted copy leaves any existing destination file in place.
if rsync --links --safe-links --times --omit-dir-times --perms --checksum \
    --compress --info=progress2 --itemize-changes --partial-dir=.rsync-partial \
    --timeout=60 -s --exclude=.git --from0 --files-from="$manifest" \
    --rsh="$ssh_command" "${preview[@]}" -- ./ "$host:${destination%/}/"; then
    exit 0
else
    status=$?
    printf 'scpfast-amd: rsync failed for %s (exit %d). Check the error above, SSH access, and target rsync.\n' \
        "$host" "$status" >&2
    exit "$status"
fi
