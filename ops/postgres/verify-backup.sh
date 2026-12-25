#!/bin/sh
set -eu

backup="${1:?Usage: sh ops/postgres/verify-backup.sh BACKUP.dump}"
postgres_image="${POSTGRES_IMAGE:-postgres:18-alpine3.24}"

if [ ! -r "$backup" ]; then
    echo "Backup is not readable: $backup" >&2
    exit 1
fi

backup_path="$(cd "$(dirname "$backup")" && pwd)/$(basename "$backup")"
container="furniture-restore-check-$$"

cleanup() {
    docker rm --force "$container" >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

docker run --detach --name "$container" \
    --env POSTGRES_PASSWORD=restore-check-only \
    --tmpfs /var/lib/postgresql:rw,nosuid,nodev,size=512m \
    --volume "$backup_path:/backup.dump:ro" \
    "$postgres_image" >/dev/null

# The image first runs a temporary server that only listens on the socket, then
# restarts. Ask over TCP so that only the final server counts as ready.
attempt=0
until docker exec "$container" pg_isready --host 127.0.0.1 --username postgres --dbname postgres >/dev/null 2>&1; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then
        echo "Temporary PostgreSQL did not become ready" >&2
        exit 1
    fi
    sleep 1
done

docker exec "$container" psql \
    --username postgres \
    --dbname postgres \
    --command "CREATE ROLE furniture_owner LOGIN NOSUPERUSER;"
docker exec "$container" createdb \
    --username postgres \
    --owner furniture_owner \
    furniture_restore

docker exec "$container" pg_restore \
    --exit-on-error \
    --no-owner \
    --no-acl \
    --username furniture_owner \
    --dbname furniture_restore \
    /backup.dump

docker exec "$container" psql \
    --username furniture_owner \
    --dbname furniture_restore \
    --tuples-only \
    --no-align \
    --command "SELECT 'products=' || count(*) FROM products UNION ALL SELECT 'categories=' || count(*) FROM categories UNION ALL SELECT 'rooms=' || count(*) FROM rooms UNION ALL SELECT 'schema=' || version_num FROM alembic_version ORDER BY 1;"

echo "Backup restore verified: $backup"
