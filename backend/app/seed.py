import logging
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal
from app.models.category import Category
from app.models.room import Room
from app.models.product import Product
from app.models.product_image import ProductImage
from app.models.product_scope import EVERY
from app.models.product_translation import ProductTranslation

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed")

VND_PER_USD = Decimal("26000")
TEN = Decimal("10")

CATEGORIES_DATA = [
    {"name": "Sofa", "slug": "sofa", "icon": "Sofa", "description": "Sofa da, nỉ cao cấp cho phòng khách", "display_order": 1},
    {"name": "Giường", "slug": "giuong", "icon": "Bed", "description": "Giường ngủ bọc nỉ, gỗ sồi sang trọng", "display_order": 2},
    {"name": "Tủ", "slug": "tu", "icon": "Archive", "description": "Tủ quần áo, tủ trang trí, tủ tivi", "display_order": 3},
    {"name": "Bàn", "slug": "ban", "icon": "Table", "description": "Bàn ăn, bàn làm việc, bàn trà", "display_order": 4},
    {"name": "Ghế", "slug": "ghe", "icon": "Armchair", "description": "Ghế thắp sáng phong cách hiện đại", "display_order": 5},
    {"name": "Kệ", "slug": "ke", "icon": "Library", "description": "Kệ sách, kệ tivi đa năng", "display_order": 6},
    {"name": "Đèn", "slug": "den", "icon": "Lamp", "description": "Đèn thả, đèn sàn trang trí tinh tế", "display_order": 7},
    {"name": "Trang trí", "slug": "trang-tri", "icon": "Sparkles", "description": "Gương, tranh, thảm và phụ kiện", "display_order": 8},
]

ROOMS_DATA = [
    {"name": "Phòng Khách", "slug": "living-room", "icon": "Tv", "description": "Không gian sinh hoạt chung ấm cúng", "display_order": 1},
    {"name": "Phòng Ngủ", "slug": "bedroom", "icon": "BedDouble", "description": "Nơi nghỉ ngơi thư giãn riêng tư", "display_order": 2},
    {"name": "Phòng Ăn", "slug": "dining-room", "icon": "Utensils", "description": "Góc ẩm thực gắn kết gia đình", "display_order": 3},
    {"name": "Phòng Làm Việc", "slug": "office", "icon": "Briefcase", "description": "Tối ưu hiệu suất và sáng tạo", "display_order": 4},
    {"name": "Sân Vườn", "slug": "outdoor", "icon": "Sun", "description": "Góc thư giãn ngoài trời thoáng đãng", "display_order": 5},
]

RAW_PRODUCTS = [
    {
        "name": "Sofa Băng Da Bò Ý Milano",
        "slug": "sofa-bang-da-bo-y-milano",
        "description": "Sofa băng 3 chỗ bọc da bò nhập khẩu Ý cao cấp. Đệm mút D40 êm ái chống sụt nát.",
        "price": Decimal("24500000"),
        "original_price": Decimal("28000000"),
        "category_slug": "sofa",
        "sub_category": None,
        "room_slugs": ["living-room"],
        "in_stock": True,
        "is_featured": True,
        "is_best_seller": True,
        "rating": 4.9,
        "dimensions": "220 x 95 x 85 cm",
        "material": "Da bò thật nhập Ý, Khung gỗ Tần bì",
        "color": "Nâu da bò",
        "specs": {"Bảo hành": "5 năm khung", "Xuất xứ": "Ý", "Chất liệu đệm": "Mút D40 cuộn lò xo"},
        "images": [
            "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=800&q=80",
            "https://images.unsplash.com/photo-1493663284031-b7e3aefcae8e?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Sofa Góc L Bọc Nỉ Bỉ Scandinavian",
        "slug": "sofa-goc-l-boc-ni-bi-scandinavian",
        "description": "Sofa góc L phong cách Bắc Âu hiện đại. Vải nỉ Bỉ thoáng khí, chống bám bụi.",
        "price": Decimal("18900000"),
        "original_price": Decimal("21500000"),
        "category_slug": "sofa",
        "sub_category": None,
        "room_slugs": ["living-room"],
        "in_stock": True,
        "is_featured": True,
        "is_best_seller": False,
        "rating": 4.8,
        "dimensions": "260 x 160 x 80 cm",
        "material": "Vải nỉ Bỉ cao cấp, Khung gỗ Sồi",
        "color": "Xám ghi",
        "specs": {"Bảo hành": "3 năm", "Xuất xứ": "Việt Nam xuất khẩu"},
        "images": [
            "https://images.unsplash.com/photo-1493663284031-b7e3aefcae8e?auto=format&fit=crop&w=800&q=80",
            "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Sofa Đơn Thư Giãn Ergonomic",
        "slug": "sofa-don-thu-gian-ergonomic",
        "description": "Ghế sofa đơn thư giãn xoay 360 độ kèm đôn để chân.",
        "price": Decimal("8500000"),
        "original_price": Decimal("9800000"),
        "category_slug": "sofa",
        "sub_category": None,
        "room_slugs": ["living-room", "office", "bedroom"],
        "in_stock": True,
        "is_featured": False,
        "is_best_seller": True,
        "rating": 4.7,
        "dimensions": "90 x 85 x 95 cm",
        "material": "Nỉ nhung cao cấp, Chân thép mạ vàng",
        "color": "Xanh Cổ Vịt",
        "specs": {"Tải trọng": "150 kg", "Góc xoay": "360 độ"},
        "images": [
            "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Giường Ngủ Bọc Nỉ Velvet Luxury",
        "slug": "giuong-ngu-boc-ni-velvet-luxury",
        "description": "Giường ngủ king size bọc nỉ nhung chần nút sang trọng phong cách Tân Cổ Điển.",
        "price": Decimal("16500000"),
        "original_price": Decimal("19000000"),
        "category_slug": "giuong",
        "sub_category": None,
        "room_slugs": ["bedroom"],
        "in_stock": True,
        "is_featured": True,
        "is_best_seller": True,
        "rating": 4.9,
        "dimensions": "180 x 200 cm",
        "material": "Nỉ nhung Tuyết, Khung gỗ Keo gia cố",
        "color": "Kem Beige",
        "specs": {"Kích thước nệm": "180x200 cm", "Bảo hành": "5 năm"},
        "images": [
            "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Giường Gỗ Sồi Tự Nhiên Japan Minimal",
        "slug": "giuong-go-soi-tu-nhien-japan-minimal",
        "description": "Giường ngủ phong cách Tối Giản Nhật Bản từ gỗ Sồi Mỹ nhập khẩu.",
        "price": Decimal("14200000"),
        "original_price": Decimal("16000000"),
        "category_slug": "giuong",
        "sub_category": None,
        "room_slugs": ["bedroom"],
        "in_stock": True,
        "is_featured": False,
        "is_best_seller": False,
        "rating": 4.8,
        "dimensions": "160 x 200 cm",
        "material": "Gỗ Sồi Mỹ chọn lọc",
        "color": "Màu tự nhiên",
        "specs": {"Sơn phủ": "Sơn lau Inchem Mỹ an toàn"},
        "images": [
            "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Bàn Ăn Mặt Đá Thạch Anh 6 Ghế",
        "slug": "ban-an-mat-da-thach-anh-6-ghe",
        "description": "Bộ bàn ăn 6 ghế mặt đá thạch anh chống xước, chống thấm chịu nhiệt tuyệt đối.",
        "price": Decimal("21000000"),
        "original_price": Decimal("25000000"),
        "category_slug": "ban",
        "sub_category": None,
        "room_slugs": ["dining-room"],
        "in_stock": True,
        "is_featured": True,
        "is_best_seller": True,
        "rating": 5.0,
        "dimensions": "160 x 85 x 75 cm",
        "material": "Đá Thạch Anh, Chân thép sơn tĩnh điện",
        "color": "Mặt đá trắng vân mây",
        "specs": {"Số ghế đi kèm": "6 ghế bọc da PU"},
        "images": [
            "https://images.unsplash.com/photo-1615066390971-03e4e1c36ddf?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Bàn Trà Đôi Tròn Mặt Đá Marble",
        "slug": "ban-tra-doi-tron-mat-da-marble",
        "description": "Bàn trà đôi mặt đá Marble vân mây lồng ghép chân kim loại mạ PVD vàng bóng.",
        "price": Decimal("4800000"),
        "original_price": Decimal("5600000"),
        "category_slug": "ban",
        "sub_category": None,
        "room_slugs": ["living-room"],
        "in_stock": True,
        "is_featured": False,
        "is_best_seller": True,
        "rating": 4.6,
        "dimensions": "Đường kính 70cm & 50cm",
        "material": "Đá Cẩm Thạch Marble, Chân Inox mạ PVD",
        "color": "Trắng vân mây / Vàng kim",
        "specs": {"Chống nước": "100%"},
        "images": [
            "https://images.unsplash.com/photo-1533090161767-e6ffed986c88?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Bàn Làm Việc Nâng Hạ Thông Minh Ergonomic",
        "slug": "ban-lam-viec-nang-ha-thong-minh-ergonomic",
        "description": "Bàn làm việc điện tử nâng hạ độ cao tự động từ 65cm - 130cm ghi nhớ 4 vị trí.",
        "price": Decimal("7900000"),
        "original_price": Decimal("9200000"),
        "category_slug": "ban",
        "sub_category": None,
        "room_slugs": ["office"],
        "in_stock": True,
        "is_featured": True,
        "is_best_seller": False,
        "rating": 4.9,
        "dimensions": "140 x 70 cm",
        "material": "Mặt gỗ MFC chống ẩm, Động cơ kép Dual Motor",
        "color": "Mặt vân gỗ Óc Chó, Chân Đen",
        "specs": {"Tốc độ nâng": "38mm/s", "Tải trọng": "120 kg"},
        "images": [
            "https://images.unsplash.com/photo-1518455027359-f3f8164ba6bd?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Tủ Quần Áo Cánh Kính Kịch Trần",
        "slug": "tu-quan-ao-canh-kinh-kich-tran",
        "description": "Tủ quần áo hiện đại hệ cánh kính cường lực khung nhôm anode nhập khẩu.",
        "price": Decimal("32000000"),
        "original_price": Decimal("36000000"),
        "category_slug": "tu",
        "sub_category": None,
        "room_slugs": ["bedroom"],
        "in_stock": True,
        "is_featured": True,
        "is_best_seller": False,
        "rating": 4.9,
        "dimensions": "240 x 60 x 260 cm",
        "material": "Gỗ MDF An Cường chống ẩm, Kính cường lực xám khói",
        "color": "Khung Đen / Kính Xám",
        "specs": {"Đèn LED": "Tích hợp LED cảm ứng mở cánh"},
        "images": [
            "https://images.unsplash.com/photo-1595428774223-ef52624120d2?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Kệ Tivi Gỗ Óc Chó Walnut Elegance",
        "slug": "ke-tivi-go-oc-cho-walnut-elegance",
        "description": "Kệ tivi mặt đá bo tròn góc an toàn cho trẻ nhỏ. Chất liệu gỗ Óc chó cao cấp.",
        "price": Decimal("11500000"),
        "original_price": Decimal("13000000"),
        "category_slug": "ke",
        "sub_category": None,
        "room_slugs": ["living-room"],
        "in_stock": True,
        "is_featured": False,
        "is_best_seller": True,
        "rating": 4.8,
        "dimensions": "200 x 40 x 45 cm",
        "material": "Gỗ Óc Chó tự nhiên, Chân Inox mạ titan",
        "color": "Nâu Óc Chó",
        "specs": {"Ngăn kéo": "Ray giảm chấn Hafele Đức"},
        "images": [
            "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Ghế Ergonomic Công Thái Học Herman",
        "slug": "ghe-ergonomic-cong-thai-hoc-herman",
        "description": "Ghế văn phòng công thái học hỗ trợ đốt sống lưng tối đa. Lưới Wintex Hàn Quốc.",
        "price": Decimal("6500000"),
        "original_price": Decimal("7500000"),
        "category_slug": "ghe",
        "sub_category": None,
        "room_slugs": ["office"],
        "in_stock": True,
        "is_featured": True,
        "is_best_seller": True,
        "rating": 5.0,
        "dimensions": "68 x 65 x 115-125 cm",
        "material": "Lưới chịu lực Wintex, Chân hợp kim nhôm nguyên khối",
        "color": "Xám Bạc",
        "specs": {"Piston": "Class 4 KGS Hàn Quốc", "Bảo hành": "5 năm"},
        "images": [
            "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=800&q=80"
        ]
    },
    {
        "name": "Đèn Thả Trần Thủy Tinh Bọt Biển Art",
        "slug": "den-tha-tran-thuy-tinh-bot-bien-art",
        "description": "Đèn thả nghệ thuật chao thủy tinh thổi thủ công tạo điểm nhấn tinh tế cho bàn ăn.",
        "price": Decimal("3200000"),
        "original_price": Decimal("3800000"),
        "category_slug": "den",
        "sub_category": "lighting",
        "room_slugs": ["dining-room", "living-room"],
        "in_stock": True,
        "is_featured": False,
        "is_best_seller": False,
        "rating": 4.7,
        "dimensions": "Đường kính chao 40cm, Dây thả 120cm",
        "material": "Thủy tinh thổi, Khung đồng mạ",
        "color": "Vàng hổ phách",
        "specs": {"Bóng đèn": "LED E27 ánh sáng ấm 3000K"},
        "images": [
            "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=800&q=80"
        ]
    }
]


def _usd_price(vnd: Decimal) -> Decimal:
    rounded = (vnd / VND_PER_USD / TEN).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * TEN
    return max(TEN, rounded) - Decimal("1")


def seed_prices(base_price: Decimal, product_number: int) -> tuple[Decimal, Decimal | None]:
    catalog_price = base_price * Decimal(3)
    if (product_number - 1) % 10 >= 7:
        return _usd_price(catalog_price), None
    if catalog_price < Decimal("15000000"):
        rate = 20 + product_number % 11
    elif catalog_price < Decimal("40000000"):
        rate = 15 + product_number % 11
    else:
        rate = 10 + product_number % 9
    sale_price = (
        catalog_price * Decimal(100 - rate) / Decimal(100) / Decimal("100000")
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * Decimal("100000")
    return _usd_price(sale_price), _usd_price(catalog_price)

async def seed_database(reference_only: bool = False):
    """Fill empty tables. reference_only adds categories and rooms but no sample products."""
    async with AsyncSessionLocal() as session:
        # Check if categories already seeded
        cat_result = await session.execute(select(Category))
        categories = cat_result.scalars().all()
        if not categories:
            logger.info("Seeding Categories...")
            cat_map = {}
            for cat_item in CATEGORIES_DATA:
                c = Category(**cat_item)
                session.add(c)
                await session.flush()
                cat_map[c.slug] = c
        else:
            cat_map = {c.slug: c for c in categories}

        # Check if rooms already seeded
        room_result = await session.execute(select(Room))
        rooms = room_result.scalars().all()
        if not rooms:
            logger.info("Seeding Rooms...")
            room_map = {}
            for room_item in ROOMS_DATA:
                r = Room(**room_item)
                session.add(r)
                await session.flush()
                room_map[r.slug] = r
        else:
            room_map = {r.slug: r for r in rooms}

        if reference_only:
            await session.commit()
            logger.info("Categories and rooms are ready.")
            return

        # Check if products already seeded
        prod_result = await session.execute(select(Product).execution_options(**EVERY))
        existing_products = prod_result.scalars().all()
        if not existing_products:
            logger.info("Seeding Products with relations...")
            new_product_count = max(1, (len(RAW_PRODUCTS) + 19) // 20)
            for product_index, source_product in enumerate(RAW_PRODUCTS):
                raw_p = source_product.copy()
                cat_slug = raw_p.pop("category_slug")
                r_slugs = raw_p.pop("room_slugs")
                img_urls = raw_p.pop("images")
                raw_p["price"], raw_p["original_price"] = seed_prices(raw_p["price"], product_index + 1)
                raw_p["specs"] = dict(raw_p.get("specs") or {})
                warranty = (raw_p.get("specs") or {}).pop("Bảo hành", None)
                variant_names = {}
                variants = []
                for position, raw_variant in enumerate(raw_p["specs"].get("variants", []), start=1):
                    variant = dict(raw_variant)
                    code = str(variant.get("code") or f"v{position}")
                    name = variant.pop("variant_name", None)
                    if name:
                        variant_names[code] = name
                    variants.append({
                        key: value
                        for key, value in {**variant, "code": code}.items()
                        if key in {"code", "price", "original_price"}
                    })
                if "variants" in raw_p["specs"]:
                    raw_p["specs"]["variants"] = variants
                translation_specs = {}
                if warranty:
                    translation_specs["warranty"] = warranty
                if variant_names:
                    translation_specs["variant_names"] = variant_names

                category_obj = cat_map.get(cat_slug)
                assigned_rooms = [room_map[rs] for rs in r_slugs if rs in room_map]

                product = Product(
                    category_id=category_obj.id if category_obj else None,
                    is_new=product_index < new_product_count,
                    **raw_p
                )
                product.rooms = assigned_rooms
                product.translations.append(
                    ProductTranslation(
                        language_code="vi",
                        name=raw_p["name"],
                        description=raw_p.get("description"),
                        dimensions_text=raw_p.get("dimensions"),
                        material=raw_p.get("material"),
                        color=raw_p.get("color"),
                        specs=translation_specs or None,
                    )
                )

                # Attach product images
                for idx, url in enumerate(img_urls):
                    product.images.append(
                        ProductImage(
                            image_url=url,
                            is_primary=(idx == 0),
                            display_order=idx
                        )
                    )

                session.add(product)

            await session.commit()
            logger.info("Successfully seeded normalized database with categories, rooms, products, and images!")
        else:
            logger.info("Database already seeded. Skipping seed execution.")

if __name__ == "__main__":
    import argparse
    import asyncio

    parser = argparse.ArgumentParser(description="Seed an empty catalogue database")
    parser.add_argument("--reference-only", action="store_true", help="Only add categories and rooms, no sample products")
    asyncio.run(seed_database(parser.parse_args().reference_only))
