"""Make product translations the localized content source.

Revision ID: 012_translation_source
Revises: 011_move_warranty_translation
"""

from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "012_translation_source"
down_revision: Union[str, None] = "011_move_warranty_translation"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

VI_REQUIRED = (
    "language_code <> 'vi' OR "
    "(name IS NOT NULL AND TRIM(name) <> '' AND slug IS NOT NULL AND TRIM(slug) <> '')"
)


def rename_spec_key(specs: Any, source: str, target: str) -> Any:
    if not isinstance(specs, dict) or source not in specs:
        return specs
    updated = dict(specs)
    if target not in updated:
        updated[target] = updated[source]
    del updated[source]
    return updated or None


def normalize_variants(specs: Any) -> tuple[Any, dict[str, str]]:
    if not isinstance(specs, dict) or not isinstance(specs.get("variants"), list):
        return specs, {}

    updated = dict(specs)
    normalized: list[Any] = []
    names: dict[str, str] = {}
    assigned: set[str] = set()

    for position, raw_variant in enumerate(specs["variants"], start=1):
        if not isinstance(raw_variant, dict):
            normalized.append(raw_variant)
            continue

        raw_code = raw_variant.get("code")
        code = raw_code.strip() if isinstance(raw_code, str) else ""
        if not code or code in assigned:
            code = f"v{position}"
            suffix = 2
            while code in assigned:
                code = f"v{position}_{suffix}"
                suffix += 1
        assigned.add(code)

        raw_name = raw_variant.get("variant_name")
        if "variant_name" in raw_variant:
            name = raw_name.strip() if isinstance(raw_name, str) else ""
            if not name:
                raise RuntimeError("Cannot migrate an empty variant_name without losing data")
            names[code] = name

        variant = {"code": code}
        for field in ("price", "original_price"):
            if field in raw_variant:
                variant[field] = raw_variant[field]
        normalized.append(variant)

    updated["variants"] = normalized
    return updated, names


def restore_variant_names(specs: Any, names: Any) -> Any:
    if not isinstance(specs, dict) or not isinstance(specs.get("variants"), list):
        return specs
    localized = names if isinstance(names, dict) else {}
    updated = dict(specs)
    variants: list[Any] = []
    for raw_variant in specs["variants"]:
        if not isinstance(raw_variant, dict):
            variants.append(raw_variant)
            continue
        variant = dict(raw_variant)
        name = localized.get(variant.get("code"))
        if isinstance(name, str) and name.strip():
            variant["variant_name"] = name
        variants.append(variant)
    updated["variants"] = variants
    return updated


def _tables():
    products = sa.table(
        "products",
        sa.column("id", sa.Integer()),
        sa.column("specs", postgresql.JSONB()),
    )
    translations = sa.table(
        "product_translations",
        sa.column("product_id", sa.Integer()),
        sa.column("language_code", sa.String()),
        sa.column("specs", postgresql.JSONB()),
    )
    return products, translations


def assert_no_trimmed_slug_collisions(connection) -> None:
    collisions = connection.execute(
        sa.text(
            """
            SELECT language_code,
                   BTRIM(slug) AS normalized_slug,
                   COUNT(*) AS row_count,
                   ARRAY_AGG(product_id ORDER BY product_id) AS product_ids
            FROM product_translations
            WHERE NULLIF(BTRIM(slug), '') IS NOT NULL
            GROUP BY language_code, BTRIM(slug)
            HAVING COUNT(*) > 1
            ORDER BY language_code, BTRIM(slug)
            """
        )
    ).mappings().all()
    if collisions:
        details = "; ".join(
            f"{row['language_code']}:{row['normalized_slug']!r} "
            f"(products {','.join(map(str, row['product_ids']))})"
            for row in collisions
        )
        raise RuntimeError(
            "Cannot trim product translation slugs because normalized values collide: "
            f"{details}. Resolve these slugs and rerun the migration."
        )


def upgrade() -> None:
    op.execute(
        """
        INSERT INTO product_translations (
            product_id, language_code, name, description, material, color,
            dimensions_text, slug
        )
        SELECT id, 'vi', BTRIM(name), description, material, color, dimensions, BTRIM(slug)
        FROM products
        ON CONFLICT (product_id, language_code) DO UPDATE SET
            name = COALESCE(NULLIF(BTRIM(product_translations.name), ''), EXCLUDED.name),
            description = COALESCE(product_translations.description, EXCLUDED.description),
            material = COALESCE(product_translations.material, EXCLUDED.material),
            color = COALESCE(product_translations.color, EXCLUDED.color),
            dimensions_text = COALESCE(product_translations.dimensions_text, EXCLUDED.dimensions_text),
            slug = COALESCE(NULLIF(BTRIM(product_translations.slug), ''), EXCLUDED.slug)
        """
    )
    op.execute(
        """
        INSERT INTO product_translations (
            product_id, language_code, name, description, material, color,
            dimensions_text, specs
        )
        SELECT id, 'en', NULLIF(BTRIM(name_en), ''), description_en, material_en,
               color_en, dimensions_en, specs_en
        FROM products
        WHERE NULLIF(BTRIM(name_en), '') IS NOT NULL
           OR NULLIF(BTRIM(description_en), '') IS NOT NULL
           OR NULLIF(BTRIM(material_en), '') IS NOT NULL
           OR NULLIF(BTRIM(color_en), '') IS NOT NULL
           OR NULLIF(BTRIM(dimensions_en), '') IS NOT NULL
           OR (specs_en IS NOT NULL AND specs_en <> '{}'::jsonb)
        ON CONFLICT (product_id, language_code) DO UPDATE SET
            name = COALESCE(NULLIF(BTRIM(product_translations.name), ''), EXCLUDED.name),
            description = CASE
                WHEN NULLIF(BTRIM(product_translations.description), '') IS NOT NULL
                THEN product_translations.description ELSE EXCLUDED.description END,
            material = CASE
                WHEN NULLIF(BTRIM(product_translations.material), '') IS NOT NULL
                THEN product_translations.material ELSE EXCLUDED.material END,
            color = COALESCE(NULLIF(BTRIM(product_translations.color), ''), EXCLUDED.color),
            dimensions_text = COALESCE(NULLIF(BTRIM(product_translations.dimensions_text), ''), EXCLUDED.dimensions_text),
            specs = NULLIF(
                COALESCE(EXCLUDED.specs, '{}'::jsonb)
                || COALESCE(product_translations.specs, '{}'::jsonb),
                '{}'::jsonb
            )
        """
    )

    connection = op.get_bind()
    products, translations = _tables()
    translation_rows = connection.execute(
        sa.select(translations.c.product_id, translations.c.language_code, translations.c.specs)
    ).mappings().all()
    translation_specs = {
        (row["product_id"], row["language_code"]): row["specs"]
        for row in translation_rows
    }

    for key, specs in list(translation_specs.items()):
        normalized = rename_spec_key(specs, "Bảo hành", "warranty")
        if normalized != specs:
            translation_specs[key] = normalized

    product_rows = connection.execute(sa.select(products.c.id, products.c.specs)).mappings().all()
    for row in product_rows:
        normalized_specs, migrated_names = normalize_variants(row["specs"])
        if normalized_specs != row["specs"]:
            connection.execute(
                products.update().where(products.c.id == row["id"]).values(specs=normalized_specs)
            )
        if migrated_names:
            key = (row["id"], "vi")
            vi_specs = dict(translation_specs.get(key) or {})
            existing_names = vi_specs.get("variant_names")
            vi_specs["variant_names"] = {
                **migrated_names,
                **(existing_names if isinstance(existing_names, dict) else {}),
            }
            translation_specs[key] = vi_specs

    for (product_id, language_code), specs in translation_specs.items():
        connection.execute(
            translations.update()
            .where(
                translations.c.product_id == product_id,
                translations.c.language_code == language_code,
            )
            .values(specs=specs)
        )

    assert_no_trimmed_slug_collisions(connection)
    op.execute(
        """
        UPDATE product_translations
        SET name = NULLIF(BTRIM(name), ''), slug = NULLIF(BTRIM(slug), '')
        """
    )
    op.create_check_constraint(
        "ck_product_translations_vi_required",
        "product_translations",
        VI_REQUIRED,
    )

    op.drop_column("products", "specs_en")
    op.drop_column("products", "color_en")
    op.drop_column("products", "material_en")
    op.drop_column("products", "dimensions_en")
    op.drop_column("products", "description_en")
    op.drop_column("products", "name_en")


def downgrade() -> None:
    op.add_column("products", sa.Column("name_en", sa.String(length=255), nullable=True))
    op.add_column("products", sa.Column("description_en", sa.Text(), nullable=True))
    op.add_column("products", sa.Column("dimensions_en", sa.String(length=255), nullable=True))
    op.add_column("products", sa.Column("material_en", sa.Text(), nullable=True))
    op.add_column("products", sa.Column("color_en", sa.String(length=100), nullable=True))
    op.add_column("products", sa.Column("specs_en", postgresql.JSONB(), nullable=True))

    connection = op.get_bind()
    products, translations = _tables()
    translation_rows = connection.execute(
        sa.select(translations.c.product_id, translations.c.language_code, translations.c.specs)
    ).mappings().all()
    translation_specs = {
        (row["product_id"], row["language_code"]): row["specs"]
        for row in translation_rows
    }

    product_rows = connection.execute(sa.select(products.c.id, products.c.specs)).mappings().all()
    for row in product_rows:
        vi_specs = translation_specs.get((row["id"], "vi")) or {}
        restored = restore_variant_names(row["specs"], vi_specs.get("variant_names"))
        if restored != row["specs"]:
            connection.execute(
                products.update().where(products.c.id == row["id"]).values(specs=restored)
            )

    for key, specs in translation_specs.items():
        restored = rename_spec_key(specs, "warranty", "Bảo hành")
        if restored != specs:
            connection.execute(
                translations.update()
                .where(
                    translations.c.product_id == key[0],
                    translations.c.language_code == key[1],
                )
                .values(specs=restored)
            )

    op.drop_constraint(
        "ck_product_translations_vi_required",
        "product_translations",
        type_="check",
    )
    op.execute(
        """
        UPDATE products AS product
        SET name_en = translation.name,
            description_en = translation.description,
            dimensions_en = translation.dimensions_text,
            material_en = translation.material,
            color_en = translation.color,
            specs_en = translation.specs
        FROM product_translations AS translation
        WHERE translation.product_id = product.id
          AND translation.language_code = 'en'
        """
    )
