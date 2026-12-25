"use client";

import Link from "next/link";
import Image from "next/image";
import { Product } from "@/types/product";
import { ArrowUpRight } from "lucide-react";
import { useTranslations, useLocale } from "next-intl";
import FavoriteButton from "@/components/FavoriteButton";
import ProductPrice from "@/components/ProductPrice";

interface ProductCardProps {
  product: Product;
}

export default function ProductCard({ product }: ProductCardProps) {
  const t = useTranslations("product");
  const tCat = useTranslations("categories");
  const tRooms = useTranslations("rooms");
  const locale = useLocale();

  const imageUrl =
    product.primary_image_url ||
    (product.images && product.images.length > 0 ? product.images[0].image_url : "") ||
    "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=800&q=80";

  const categorySlug = product.category_slug || product.category?.slug;
  const fallbackCategoryName = product.category_name || product.category?.name || t("category_fallback");
  const categoryName =
    categorySlug && tCat.has(categorySlug)
      ? tCat(categorySlug)
      : fallbackCategoryName;

  const roomNames =
    product.rooms && product.rooms.length > 0
      ? product.rooms.map((r) => tRooms.has(r.slug) ? tRooms(r.slug) : r.name).join(", ")
      : product.room_slugs && product.room_slugs.length > 0
      ? product.room_slugs.map((slug) => tRooms.has(slug) ? tRooms(slug) : slug).join(", ")
      : "";

  return (
    <div className="group relative bg-white rounded-2xl border border-neutral-200/80 overflow-hidden shadow-sm hover:shadow-xl transition-all duration-300 flex flex-col h-full">
      {/* Image Container */}
      <div className="relative w-full aspect-[4/3] bg-neutral-100 overflow-hidden">
        <Image
          src={imageUrl}
          alt={product.name}
          fill
          sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
          className="object-cover object-center group-hover:scale-105 transition-transform duration-500"
        />

        <div className="absolute bottom-3 right-3 z-10">
          <FavoriteButton productId={product.id} />
        </div>

        {/* Badges Container */}
        <div className="absolute top-3 left-3 right-3 flex flex-wrap items-center justify-between gap-1.5 pointer-events-none">
          <div className="flex flex-wrap gap-1.5">
            {product.is_new && (
              <span className="px-2.5 py-1 text-[11px] font-semibold tracking-wider uppercase bg-sky-500 text-white rounded-md shadow-sm">
                {t("new_arrival")}
              </span>
            )}
            {product.is_featured && (
              <span className="px-2.5 py-1 text-[11px] font-semibold tracking-wider uppercase bg-brand-600 text-white rounded-md shadow-sm">
                {t("featured")}
              </span>
            )}
            {product.is_best_seller && (
              <span className="px-2.5 py-1 text-[11px] font-semibold tracking-wider uppercase bg-amber-500 text-white rounded-md shadow-sm">
                {t("best_seller")}
              </span>
            )}
          </div>

          <span
            className={`px-2.5 py-1 text-[11px] font-medium rounded-md shadow-sm ${
              product.in_stock
                ? "bg-emerald-500/90 text-white backdrop-blur-sm"
                : "bg-neutral-800/90 text-neutral-300 backdrop-blur-sm"
            }`}
          >
            {product.in_stock ? t("in_stock") : t("out_of_stock")}
          </span>
        </div>
      </div>

      {/* Content Container */}
      <div className="p-5 flex-1 flex flex-col justify-between space-y-4">
        <div className="space-y-2">
          {/* Category & Room badges */}
          <div className="flex flex-wrap items-center gap-2 text-xs text-neutral-500">
            <span className="font-medium text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
              {categoryName}
            </span>
            {roomNames && <span className="text-neutral-400">• {roomNames}</span>}
          </div>

          {/* Name */}
          <h3 className="font-semibold text-neutral-900 text-base line-clamp-1 group-hover:text-brand-600 transition-colors">
            {/* Stretched over the whole card, so the photo opens the product too. */}
            <Link href={`/${locale}/product/${product.id}`} className="after:absolute after:inset-0">
              {product.name}
            </Link>
          </h3>

          {/* Description */}
          {product.description && (
            <p className="text-xs text-neutral-500 line-clamp-2 leading-relaxed font-light">
              {product.description}
            </p>
          )}
        </div>

        {/* Price & Action Footer */}
        <div className="pt-3 border-t border-neutral-100 flex items-center justify-between">
          <ProductPrice
            price={product.price}
            originalPrice={product.original_price}
            priceOnRequest={product.price_on_request}
          />

          <Link
            href={`/${locale}/product/${product.id}`}
            className="inline-flex items-center gap-1 text-xs font-semibold text-neutral-700 group-hover:text-brand-600 bg-neutral-100 group-hover:bg-brand-50 px-3 py-2 rounded-lg transition-colors"
          >
            <span>{t("detail")}</span>
            <ArrowUpRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
          </Link>
        </div>
      </div>
    </div>
  );
}
