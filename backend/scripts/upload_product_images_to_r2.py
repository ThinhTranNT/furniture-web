import argparse
import mimetypes
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import boto3
from botocore.config import Config
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "media" / "cleaned"
ENV = ROOT / ".env.r2"
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


def load_settings() -> dict[str, str]:
    settings = {key: (value or "").strip() for key, value in dotenv_values(ENV).items()}
    required = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET", "R2_PREFIX")
    missing = [key for key in required if not settings.get(key)]
    if missing:
        raise RuntimeError(f"Missing values in {ENV.name}: {', '.join(missing)}")
    return settings


def source_files() -> list[Path]:
    if not SOURCE.is_dir():
        raise RuntimeError(f"Source directory not found: {SOURCE}")
    return sorted(path for path in SOURCE.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES)


def object_key(prefix: str, path: Path) -> str:
    return f"{prefix.strip('/')}/{path.name}"


def remote_objects(client, bucket: str, prefix: str) -> dict[str, int]:
    key_prefix = f"{prefix.strip('/')}/"
    objects: dict[str, int] = {}
    paginator = client.get_paginator("list_objects_v2")
    print(f"listing_remote={bucket}/{key_prefix}", flush=True)
    for page_number, page in enumerate(paginator.paginate(Bucket=bucket, Prefix=key_prefix), start=1):
        objects.update({item["Key"]: item["Size"] for item in page.get("Contents", [])})
        print(f"listed_page={page_number} remote_objects={len(objects)}", flush=True)
    return objects


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload product images to Cloudflare R2")
    parser.add_argument("--check", action="store_true", help="Validate local configuration without connecting to R2")
    parser.add_argument("--remote-check", action="store_true", help="Check R2 access without uploading")
    parser.add_argument("--overwrite", action="store_true", help="Replace remote objects whose sizes differ")
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()

    settings = load_settings()
    files = source_files()
    total_bytes = sum(path.stat().st_size for path in files)
    prefix = settings["R2_PREFIX"].strip("/")
    print(
        f"source_files={len(files)} source_mib={total_bytes / 1024 / 1024:.1f} "
        f"target={settings['R2_BUCKET']}/{prefix}"
    )
    if args.check:
        assert object_key("Media/products/", Path("image.jpg")) == "Media/products/image.jpg"
        print("check ok")
        return

    if args.workers < 1:
        raise RuntimeError("--workers must be at least 1")

    client = boto3.client(
        "s3",
        endpoint_url=f"https://{settings['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        aws_access_key_id=settings["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=settings["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
        config=Config(
            connect_timeout=10,
            read_timeout=30,
            retries={"max_attempts": 5, "mode": "adaptive"},
            max_pool_connections=args.workers,
        ),
    )
    if args.remote_check:
        response = client.list_objects_v2(
            Bucket=settings["R2_BUCKET"],
            Prefix=f"{prefix}/",
            MaxKeys=1,
        )
        print(f"remote check ok; prefix_has_objects={bool(response.get('Contents'))}")
        return

    remote_before = remote_objects(client, settings["R2_BUCKET"], prefix)
    expected = {object_key(prefix, path): path.stat().st_size for path in files}
    conflicts = [
        path
        for path in files
        if object_key(prefix, path) in remote_before
        and remote_before[object_key(prefix, path)] != path.stat().st_size
    ]
    if conflicts and not args.overwrite:
        raise RuntimeError(
            f"Refusing to overwrite {len(conflicts)} objects with the same key but a different size; "
            "inspect them or rerun with --overwrite"
        )
    pending = [
        path
        for path in files
        if object_key(prefix, path) not in remote_before or path in conflicts
    ]
    print(f"remote_existing={len(remote_before)} upload_pending={len(pending)}")

    def upload(path: Path) -> str:
        key = object_key(prefix, path)
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        with path.open("rb") as body:
            client.put_object(
                Bucket=settings["R2_BUCKET"],
                Key=key,
                Body=body,
                ContentLength=path.stat().st_size,
                ContentType=content_type,
            )
        return key

    completed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(upload, path) for path in pending]
        for future in as_completed(futures):
            future.result()
            completed += 1
            if completed % 250 == 0 or completed == len(pending):
                print(f"uploaded={completed}/{len(pending)}", flush=True)

    remote_after = remote_objects(client, settings["R2_BUCKET"], prefix)
    mismatches = [key for key, size in expected.items() if remote_after.get(key) != size]
    if mismatches:
        raise RuntimeError(f"R2 verification failed for {len(mismatches)} objects")
    extras = len(set(remote_after) - set(expected))
    print(f"verified={len(expected)} extra_remote_objects={extras}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nUpload interrupted; rerun the same command to resume.")
        raise SystemExit(130)
