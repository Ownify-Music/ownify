#!/bin/sh
# Prepare the data directories, then run the command as PUID:PGID.
#
# On a fresh Linux install Docker creates the ./data bind mount and the
# folders other containers mount from it (./data/navidrome, ./data/caddy,
# ...) owned by root, so neither an unprivileged backend
# nor the owner on the host could create anything in them. The container
# therefore starts as root and:
#   - creates the database, backup, music and import folders it writes to, the
#     folders of the core's other services (Navidrome, Caddy, rclone, the file manager), plus the
#     folders modules list in OWNIFY_DATA_DIRS (space-separated absolute
#     paths under /data), taking over every folder it creates on the way;
#   - takes over /data itself and its direct children that root owns;
#   - takes over whatever root owns inside the folders of those services:
#     those services ran as root before and now run as PUID:PGID.
# Never anything else: the contents of other folders stay as they are.
# Then it drops to PUID:PGID for good. Started as another user (e.g.
# `user:` in compose) it runs the command unchanged.
set -eu

if [ "$(id -u)" != "0" ]; then
    exec "$@"
fi

uid="${PUID:-1000}"
gid="${PGID:-1000}"
data_root="/data"

take_over() {
    chown "$uid:$gid" "$1" 2>/dev/null \
        || echo "docker-entrypoint: cannot chown $1 to $uid:$gid" >&2
}

# create $1 and the missing folders above it, taking over each one created;
# an existing root-owned folder on the way (below /data) is taken over too
prepare_dir() {
    case "$1" in
        /*) ;;
        *) return 0 ;;
    esac
    parent="$(dirname "$1")"
    case "$parent" in
        "$data_root"/*) prepare_dir "$parent" ;;
        *)
            if [ "$parent" != "/" ] && [ ! -d "$parent" ]; then
                mkdir -p "$parent"
            fi
            ;;
    esac
    if [ ! -d "$1" ]; then
        mkdir "$1"
        take_over "$1"
    elif [ "$(stat -c %u "$1")" = "0" ]; then
        take_over "$1"
    fi
}

# folders of the core's services that run as PUID:PGID (compose `user:`)
service_dirs="$data_root/navidrome $data_root/caddy/data $data_root/caddy/config $data_root/rclone $data_root/filebrowser"

# shellcheck disable=SC2086  # OWNIFY_DATA_DIRS is a space-separated list
for dir in \
    "$(dirname "${DATABASE_PATH:-/data/backend/ownify.db}")" \
    "${BACKUP_DIR:-/data/backups}" \
    "${MUSIC_DIR:-/data/music}" \
    "${IMPORT_DIR:-/data/import}" \
    $service_dirs \
    ${OWNIFY_DATA_DIRS:-}; do
    prepare_dir "$dir"
done

# shellcheck disable=SC2086
for dir in $service_dirs; do
    if [ -d "$dir" ]; then
        find "$dir" -xdev -uid 0 -exec chown -h "$uid:$gid" {} + 2>/dev/null \
            || echo "docker-entrypoint: cannot take over $dir" >&2
    fi
done

if [ -d "$data_root" ]; then
    for dir in "$data_root" "$data_root"/*/; do
        dir="${dir%/}"
        if [ -d "$dir" ] && [ ! -L "$dir" ] && [ "$(stat -c %u "$dir")" = "0" ]; then
            take_over "$dir"
        fi
    done
fi

exec setpriv --reuid="$uid" --regid="$gid" --clear-groups -- "$@"
