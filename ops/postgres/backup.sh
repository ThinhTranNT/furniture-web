#!/bin/sh
set -eu

compose_file="${COMPOSE_FILE:-docker-compose.prod.yml}"
postgres_image="${POSTGRES_IMAGE:-postgres:18-alpine3.24}"
output="${1:-backups/furniture-$(date -u +%Y%m%dT%H%M%SZ).dump}"

if [ -e "$output" ]; then
    echo "Refusing to overwrite existing backup: $output" >&2
    exit 1
fi

mkdir -p "$(dirname "$output")"
partial="${output}.partial"
trap 'rm -f "$partial"' EXIT HUP INT TERM

docker compose -f "$compose_file" exec -T db sh -eu -c '
    export PGPASSWORD="$(cat /run/secrets/postgres_owner_password)"
    exec pg_dump \
        --username furniture_owner \
        --dbname "$POSTGRES_DB" \
        --format custom \
        --no-owner \
        --no-acl
' > "$partial"

test -s "$partial"
backup_path="$(cd "$(dirname "$partial")" && pwd)/$(basename "$partial")"
docker run --rm --volume "$backup_path:/backup.dump:ro" "$postgres_image" \
    pg_restore --list /backup.dump >/dev/null

mv "$partial" "$output"
trap - EXIT HUP INT TERM
echo "Backup created and validated: $output"
