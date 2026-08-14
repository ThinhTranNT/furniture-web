"""Fill missing English and Khmer product translations in the local database.

The script deliberately never overwrites non-empty translated content. Google
Translate results are cached locally so an interrupted run can resume without
repeating completed requests.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
# This maintenance process never needs debug mode. Override the machine-level
# DEBUG=release value so Settings can validate without changing application env.
os.environ["DEBUG"] = "false"

from sqlalchemy import select  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import AsyncSessionLocal, engine  # noqa: E402
from app.models.product_translation import ProductTranslation  # noqa: E402


TARGET_LANGUAGES = ("en", "km")
TEXT_FIELDS = (
    "name",
    "description",
    "short_description",
    "material",
    "color",
    "dimensions_text",
    "seo_title",
    "seo_description",
)
SEPARATOR = "\n[[[SPLIT_9F4E]]]\n"
TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
MOZHI_INSTANCES = (
    "https://mozhi.pussthecat.org",
    "https://mozhi.adminforge.de",
    "https://mozhi.bloat.cat",
    "https://mozhi.catsarch.com",
)
TRANSLATION_OVERRIDES = {
    "km": {
        "Bộ ghế sofa bed 1m7 GBL1 bật giường nằm vải nhung": (
            "ឈុតសាឡុងគ្រែ GBL1 ប្រវែង 1m7 ក្រណាត់វល្លិ៍"
        ),
        "Bộ ghế sofa L chia múi GT269 Sudie 3m1 x 1m5 phối màu da": (
            "ឈុតសាឡុងរាងអក្សរ L GT269 Sudie ទំហំ 3m1 x 1m5 ស្បែកពីរពណ៌"
        ),
        "Bàn sofa phòng khách oval 1m1 BSF91 Juntura cho gia đình": (
            "តុកាហ្វេបន្ទប់ទទួលភ្ញៀវរាងពងក្រពើ BSF91 Juntura ប្រវែង 1m1 សម្រាប់គ្រួសារ"
        ),
        "Bộ ghế sofa nỉ trắng kem KHQ157 Gouchi phòng khách đẹp": (
            "ឈុតសាឡុងក្រណាត់ពណ៌សក្រែម KHQ157 Gouchi សម្រាប់បន្ទប់ទទួលភ្ញៀវដ៏ស្រស់ស្អាត"
        ),
    }
}
DEFAULT_CACHE = BACKEND_DIR / ".translation-cache.json"


def is_present(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def slugify(value: str, product_id: int, _language_code: str = "en") -> str:
    normalized = unicodedata.normalize("NFKD", value)
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^\w]+", "-", normalized.lower(), flags=re.UNICODE).strip("-_")
    if not slug:
        slug = "product"
    suffix = f"-{product_id}"
    return f"{slug[: 255 - len(suffix)].rstrip('-')}{suffix}"


def make_batches(values: Iterable[str], max_chars: int) -> list[list[str]]:
    batches: list[list[str]] = []
    current: list[str] = []
    current_length = 0
    separator_length = len(SEPARATOR)
    for value in values:
        extra = len(value) + (separator_length if current else 0)
        if current and current_length + extra > max_chars:
            batches.append(current)
            current = []
            current_length = 0
            extra = len(value)
        current.append(value)
        current_length += extra
    if current:
        batches.append(current)
    return batches


def _request_translation(language_code: str, values: list[str]) -> list[str]:
    body = urlencode(
        {
            "client": "gtx",
            "sl": "vi",
            "tl": language_code,
            "dt": "t",
            "q": SEPARATOR.join(values),
        }
    ).encode("utf-8")
    request = Request(
        TRANSLATE_URL,
        data=body,
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded"},
    )
    with urlopen(request, timeout=45) as response:
        payload = json.load(response)
    translated = "".join(part[0] for part in payload[0] if part and part[0])
    results = [part.strip() for part in translated.split(SEPARATOR.strip())]
    if len(results) != len(values) or any(not result for result in results):
        raise ValueError(f"Translation boundary mismatch: expected {len(values)}, got {len(results)}")
    return results


def _request_mozhi_translation(language_code: str, values: list[str]) -> list[str]:
    parameters = urlencode(
        {
            "engine": "google",
            "from": "vi",
            "to": language_code,
            "text": SEPARATOR.join(values),
        }
    )
    errors: list[str] = []
    for instance in MOZHI_INSTANCES:
        try:
            request = Request(
                f"{instance}/api/translate?{parameters}",
                headers={"User-Agent": "FurnitureCatalogTranslation/1.0"},
            )
            with urlopen(request, timeout=30) as response:
                payload = json.load(response)
            translated = payload["translated-text"]
            results = [part.strip() for part in translated.split(SEPARATOR.strip())]
            if len(results) == len(values) and all(results):
                return results
        except (HTTPError, URLError, TimeoutError, KeyError, json.JSONDecodeError) as error:
            errors.append(f"{instance}: {error}")
    raise RuntimeError("All Mozhi instances failed: " + "; ".join(errors))


def translate_batch(language_code: str, values: list[str]) -> dict[str, str]:
    """Translate a batch; split it recursively if the service alters a boundary."""
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            results = _request_translation(language_code, values)
            return dict(zip(values, results, strict=True))
        except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError) as error:
            last_error = error
            if isinstance(error, HTTPError) and error.code == 429:
                break
            else:
                time.sleep(min(2**attempt, 12))
    try:
        results = _request_mozhi_translation(language_code, values)
        return dict(zip(values, results, strict=True))
    except RuntimeError as error:
        last_error = error
    if len(values) > 1:
        middle = len(values) // 2
        return {
            **translate_batch(language_code, values[:middle]),
            **translate_batch(language_code, values[middle:]),
        }
    raise RuntimeError(f"Could not translate text to {language_code}: {last_error}") from last_error


def load_cache(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {language: {} for language in TARGET_LANGUAGES}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        language: dict(payload.get(language, {}))
        for language in TARGET_LANGUAGES
    }


def save_cache(path: Path, cache: dict[str, dict[str, str]]) -> None:
    temporary = path.with_suffix(f"{path.suffix}.tmp")
    temporary.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def snapshot(row: ProductTranslation) -> dict[str, Any]:
    return {
        "product_id": row.product_id,
        "language_code": row.language_code,
        **{field: getattr(row, field) for field in TEXT_FIELDS},
        "slug": row.slug,
        "specs": dict(row.specs or {}),
    }


async def load_rows() -> dict[tuple[int, str], dict[str, Any]]:
    async with AsyncSessionLocal() as session:
        rows = (await session.execute(select(ProductTranslation))).scalars().all()
        return {(row.product_id, row.language_code): snapshot(row) for row in rows}


def required_source_texts(
    rows: dict[tuple[int, str], dict[str, Any]], language_code: str
) -> set[str]:
    required: set[str] = set()
    product_ids = sorted(product_id for product_id, code in rows if code == "vi")
    for product_id in product_ids:
        source = rows[(product_id, "vi")]
        target = rows.get((product_id, language_code), {})
        for field in TEXT_FIELDS:
            source_value = source.get(field)
            if is_present(source_value) and not is_present(target.get(field)):
                required.add(source_value)

        source_specs = source.get("specs") or {}
        target_specs = target.get("specs") or {}
        if is_present(source_specs.get("warranty")) and not is_present(target_specs.get("warranty")):
            required.add(source_specs["warranty"])
        source_variants = source_specs.get("variant_names") or {}
        target_variants = target_specs.get("variant_names") or {}
        for code, value in source_variants.items():
            if is_present(value) and not is_present(target_variants.get(code)):
                required.add(value)
    return required


def fill_translation_cache(
    rows: dict[tuple[int, str], dict[str, Any]],
    cache: dict[str, dict[str, str]],
    cache_path: Path,
    max_chars: int,
    workers: int,
) -> None:
    for language_code in TARGET_LANGUAGES:
        required = required_source_texts(rows, language_code)
        missing = sorted(value for value in required if not is_present(cache[language_code].get(value)))
        batches = make_batches(missing, max_chars)
        print(
            f"{language_code}: {len(required)} unique texts, "
            f"{len(missing)} uncached in {len(batches)} batches",
            flush=True,
        )
        if not batches:
            continue
        completed = 0
        failures: list[Exception] = []
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(translate_batch, language_code, batch): batch
                for batch in batches
            }
            for future in as_completed(futures):
                try:
                    cache[language_code].update(future.result())
                except Exception as error:  # keep every successful concurrent batch cached
                    failures.append(error)
                completed += 1
                if completed % 5 == 0 or completed == len(batches):
                    save_cache(cache_path, cache)
                    print(f"{language_code}: translated {completed}/{len(batches)} batches", flush=True)
        if failures:
            raise RuntimeError(
                f"{len(failures)} {language_code} translation batches failed; rerun to resume from cache"
            ) from failures[0]


def translated(cache: dict[str, dict[str, str]], language_code: str, value: Any) -> str | None:
    if not is_present(value):
        return None
    override = TRANSLATION_OVERRIDES.get(language_code, {}).get(value)
    if override:
        return override
    result = cache[language_code].get(value)
    if not is_present(result):
        raise RuntimeError(f"Missing cached {language_code} translation for: {value[:80]!r}")
    return result


async def persist_translations(cache: dict[str, dict[str, str]]) -> dict[str, int]:
    counts = {language: 0 for language in TARGET_LANGUAGES}
    async with AsyncSessionLocal() as session:
        database_rows = (await session.execute(select(ProductTranslation))).scalars().all()
        rows = {(row.product_id, row.language_code): row for row in database_rows}
        product_ids = sorted(product_id for product_id, code in rows if code == "vi")

        for product_id in product_ids:
            source = rows[(product_id, "vi")]
            for language_code in TARGET_LANGUAGES:
                target = rows.get((product_id, language_code))
                if target is None:
                    target = ProductTranslation(product_id=product_id, language_code=language_code)
                    session.add(target)
                    rows[(product_id, language_code)] = target

                changed = False
                for field in TEXT_FIELDS:
                    source_value = getattr(source, field)
                    if is_present(source_value) and not is_present(getattr(target, field)):
                        setattr(target, field, translated(cache, language_code, source_value))
                        changed = True

                if is_present(target.name) and not is_present(target.slug):
                    slug_source = target.name
                    if language_code == "km":
                        english = rows.get((product_id, "en"))
                        slug_source = english.name if english and is_present(english.name) else source.name
                    target.slug = slugify(slug_source, product_id)
                    changed = True

                source_specs = source.specs or {}
                target_specs = dict(target.specs or {})
                if is_present(source_specs.get("warranty")) and not is_present(target_specs.get("warranty")):
                    target_specs["warranty"] = translated(cache, language_code, source_specs["warranty"])
                    changed = True

                source_variants = source_specs.get("variant_names") or {}
                target_variants = dict(target_specs.get("variant_names") or {})
                for code, value in source_variants.items():
                    if is_present(value) and not is_present(target_variants.get(code)):
                        target_variants[code] = translated(cache, language_code, value)
                        changed = True
                if target_variants:
                    target_specs["variant_names"] = target_variants
                if changed:
                    target.specs = target_specs or None
                    counts[language_code] += 1

        await session.commit()
    return counts


def assert_local_postgres() -> None:
    parsed = urlparse(settings.async_database_url)
    if not parsed.scheme.startswith("postgresql") or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError(
            "Refusing to modify a non-local database. "
            f"Configured target is {parsed.scheme}://{parsed.hostname or ''}{parsed.path}"
        )


async def run(args: argparse.Namespace) -> None:
    try:
        assert_local_postgres()
        rows = await load_rows()
        vi_count = sum(code == "vi" for _, code in rows)
        if not vi_count:
            raise RuntimeError("No Vietnamese source translations were found")
        print(f"Loaded {vi_count} Vietnamese products from the local database", flush=True)

        cache = load_cache(args.cache)
        fill_translation_cache(rows, cache, args.cache, args.batch_chars, args.workers)
        save_cache(args.cache, cache)
        counts = await persist_translations(cache)
        print(f"Database updated: en={counts['en']}, km={counts['km']}", flush=True)
    finally:
        await engine.dispose()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--batch-chars", type=int, default=3500)
    parser.add_argument("--workers", type=int, default=4)
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
