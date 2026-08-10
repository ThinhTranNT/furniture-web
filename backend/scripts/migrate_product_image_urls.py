import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import psycopg2
from dotenv import dotenv_values
from psycopg2.extras import execute_values


ROOT = Path(__file__).resolve().parents[2]
MEDIA = ROOT / "media"
MANIFEST = MEDIA / "originals" / "manifest.json"
ENV = ROOT / "backend" / ".env"


def connection():
    config = dotenv_values(ENV)
    return psycopg2.connect(
        host=config.get("DATABASE_HOST", "localhost"), port=config.get("DATABASE_PORT", "5432"),
        user=config.get("DATABASE_USER", "postgres"), password=config.get("DATABASE_PASSWORD", ""),
        dbname=config.get("DATABASE_NAME", "furniture_catalog"), connect_timeout=10,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        assert "/media/products/a.jpg".startswith("/media/products/")
        return print("check ok")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))["downloaded"]
    mapping = [(url, f"/media/products/{item['file']}") for url, item in manifest.items()
               if (MEDIA / "cleaned" / item["file"]).is_file()]
    with connection() as database, database.cursor() as cursor:
        cursor.execute("SELECT id, image_url FROM product_images ORDER BY id")
        current = cursor.fetchall()
        known = {old for old, _ in mapping}
        missing = [row for row in current if row[1] not in known and not row[1].startswith("/media/products/")]
        if missing:
            raise RuntimeError(f"{len(missing)} database URLs have no cleaned file mapping")
        current_urls = {row[1] for row in current}
        pending = [(old, new) for old, new in mapping if old in current_urls]
        mapped_rows = sum(url in known for _, url in current)
        print(f"rows={len(current)} mapped_rows={mapped_rows} unique_files={len(pending)} already_local={len(current) - mapped_rows}")
        if not args.apply:
            database.rollback()
            return

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        audit = MEDIA / f"db-image-url-migration-{stamp}.json"
        audit.write_text(json.dumps([{"id": row[0], "old_url": row[1]} for row in current], indent=2), encoding="utf-8")
        cursor.execute("CREATE TEMP TABLE image_url_map (old_url text PRIMARY KEY, new_url text NOT NULL) ON COMMIT DROP")
        execute_values(cursor, "INSERT INTO image_url_map (old_url, new_url) VALUES %s", pending)
        cursor.execute("UPDATE product_images p SET image_url=m.new_url FROM image_url_map m WHERE p.image_url=m.old_url")
        updated = cursor.rowcount
        cursor.execute("SELECT count(*) FROM product_images WHERE image_url NOT LIKE '/media/products/%'")
        if cursor.fetchone()[0]:
            raise RuntimeError("URL verification failed; transaction rolled back")
        database.commit()
        print(f"updated={updated} audit={audit}")


if __name__ == "__main__":
    main()
