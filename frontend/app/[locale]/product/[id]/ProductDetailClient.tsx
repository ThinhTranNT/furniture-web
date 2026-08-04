"use client";

import Link from "next/link";
import { Product, Room } from "@/types/product";
import { formatVND } from "@/lib/format";
import { ArrowLeft, CheckCircle2, XCircle, Tag, Info } from "lucide-react";
import ProductGallery from "@/components/ProductGallery";
import { useTranslations, useLocale } from "next-intl";

interface ProductDetailClientProps {
  product: Product;
}

export default function ProductDetailClient({ product }: ProductDetailClientProps) {
  const t = useTranslations("product");
  const tCat = useTranslations("categories");
  const tRooms = useTranslations("rooms");
  const tSub = useTranslations("sub_categories");
  const locale = useLocale();

  const categorySlug = product.category_slug || product.category?.slug;
  const fallbackCategoryName = product.category_name || product.category?.name || "Nội thất";
  const categoryName =
    categorySlug && tCat.has(categorySlug)
      ? tCat(categorySlug)
      : fallbackCategoryName;

  const roomItems =
    product.rooms && product.rooms.length > 0
      ? product.rooms.map((r: Room) => ({ slug: r.slug, name: tRooms.has(r.slug) ? tRooms(r.slug) : r.name }))
      : product.room_slugs && product.room_slugs.length > 0
      ? product.room_slugs.map((slug: string) => ({ slug, name: tRooms.has(slug) ? tRooms(slug) : slug }))
      : [];

  const subCategoryLabel = product.sub_category
    ? tSub.has(product.sub_category)
      ? tSub(product.sub_category)
      : product.sub_category
    : typeof product.specs?.child_category === "string"
    ? product.specs.child_category
    : null;
  const sku = typeof product.specs?.sku === "string" ? product.specs.sku : null;
  const variants = Array.isArray(product.specs?.variants)
    ? product.specs.variants.filter(
        (variant: unknown): variant is { variant_name: string; price: number } =>
          !!variant &&
          typeof variant === "object" &&
          typeof (variant as { variant_name?: unknown }).variant_name === "string" &&
          typeof (variant as { price?: unknown }).price === "number"
      )
    : [];
  const hiddenSpecKeys = ["sku", "variants", "child_category", "price_on_request", "room_en", "parent_category_en"];
  const visibleSpecs = Object.entries(product.specs || {}).filter(([key]) => !hiddenSpecKeys.includes(key));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-12">
      {/* Back Button */}
      <div>
        <Link
          href={`/${locale}/products`}
          className="inline-flex items-center gap-2 text-sm font-semibold text-neutral-600 hover:text-neutral-900 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>{t("back_to_list")}</span>
        </Link>
      </div>

      {/* Product Detail Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 xl:gap-14 items-start">
        {/* Left: Image Showcase & Gallery */}
        <div className="lg:col-span-7">
          <ProductGallery
            productName={product.name}
            primaryImageUrl={product.primary_image_url}
            images={product.images}
            isFeatured={product.is_featured}
            isBestSeller={product.is_best_seller}
          />
        </div>

        {/* Right: Product Info */}
        <div className="lg:col-span-5 space-y-8">
          <div className="space-y-4">
            {/* Category & Sub-category Badges */}
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="font-semibold text-brand-700 bg-brand-50 px-3 py-1 rounded-md border border-brand-200/60">
                {categoryName}
              </span>
              {subCategoryLabel && (
                <span className="font-medium text-neutral-600 bg-neutral-100 px-2.5 py-1 rounded-md">
                  {subCategoryLabel}
                </span>
              )}
            </div>

            {/* Title */}
            <h1 className="text-2xl sm:text-3xl font-bold text-neutral-900 leading-tight">
              {product.name}
            </h1>

            {/* EN Disclaimer Notice if locale is en */}
            {locale === "en" && (
              <div className="flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs font-medium">
                <Info className="w-4 h-4 text-amber-600 shrink-0" />
                <span>{t("vn_data_disclaimer")}</span>
              </div>
            )}

            {/* Price */}
            <div className="p-4 rounded-2xl bg-neutral-100/70 border border-neutral-200/60 flex items-center justify-between">
              <div>
                <span className="text-xs uppercase tracking-wider text-neutral-400 font-medium block">
                  {t("price_catalog")}
                </span>
                <span className="text-2xl sm:text-3xl font-extrabold text-neutral-900">
                  {formatVND(product.price, t("contact"))}
                </span>
              </div>

              <div
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold ${
                  product.in_stock
                    ? "bg-emerald-100 text-emerald-800 border border-emerald-200"
                    : "bg-neutral-200 text-neutral-700"
                }`}
              >
                {product.in_stock ? (
                  <>
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    <span>{t("in_stock")}</span>
                  </>
                ) : (
                  <>
                    <XCircle className="w-4 h-4 text-neutral-500" />
                    <span>{t("out_of_stock")}</span>
                  </>
                )}
              </div>
            </div>

            {/* Description */}
            {product.description && (
              <p className="whitespace-pre-line text-sm text-neutral-600 font-light leading-relaxed">
                {product.description}
              </p>
            )}
          </div>

          {/* Rooms Applied Tags */}
          {roomItems.length > 0 && (
            <div className="space-y-2">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-neutral-400">
                {t("suitable_rooms")}
              </h4>
              <div className="flex flex-wrap gap-2">
                {roomItems.map((r: { slug: string; name: string }) => (
                  <span
                    key={r.slug}
                    className="px-3 py-1.5 bg-white border border-neutral-200 rounded-xl text-xs font-medium text-neutral-800 shadow-sm"
                  >
                    {r.name}
                  </span>
                ))}
              </div>
            </div>
          )}

          {variants.length > 0 && (
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-neutral-900 flex items-center gap-2">
                <Tag className="w-4 h-4 text-brand-600" />
                <span>{t("variants")}</span>
              </h3>
              <div className="overflow-hidden rounded-2xl border border-neutral-200 bg-white divide-y divide-neutral-100">
                {variants.map((variant) => {
                  const isCurrent = Number(variant.price) === Number(product.price);
                  return (
                    <div key={`${variant.variant_name}-${variant.price}`} className="flex items-center justify-between gap-4 p-3.5 text-sm">
                      <span className="font-medium text-neutral-700">{variant.variant_name}</span>
                      <div className="text-right">
                        <span className="font-bold text-neutral-900">{formatVND(variant.price, t("contact"))}</span>
                        {isCurrent && <span className="ml-2 rounded-full bg-brand-50 px-2 py-0.5 text-[10px] font-semibold text-brand-700">{t("current_variant")}</span>}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Product Specifications Table */}
          {(product.dimensions || product.material || product.color || sku || visibleSpecs.length > 0) && (
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-neutral-900 flex items-center gap-2">
                <Tag className="w-4 h-4 text-brand-600" />
                <span>{t("specifications")}</span>
              </h3>

              <div className="bg-white rounded-2xl border border-neutral-200 overflow-hidden divide-y divide-neutral-100 text-xs">
                {sku && (
                  <div className="grid grid-cols-3 p-3.5">
                    <span className="font-medium text-neutral-500">SKU</span>
                    <span className="col-span-2 font-semibold text-neutral-900">{sku}</span>
                  </div>
                )}
                {product.dimensions && (
                  <div className="grid grid-cols-3 p-3.5">
                    <span className="font-medium text-neutral-500">{t("dimensions")}</span>
                    <span className="col-span-2 font-semibold text-neutral-900">{product.dimensions}</span>
                  </div>
                )}
                {product.material && (
                  <div className="grid grid-cols-3 p-3.5">
                    <span className="font-medium text-neutral-500">{t("material")}</span>
                    <span className="col-span-2 font-semibold text-neutral-900">{product.material}</span>
                  </div>
                )}
                {product.color && (
                  <div className="grid grid-cols-3 p-3.5">
                    <span className="font-medium text-neutral-500">{t("color")}</span>
                    <span className="col-span-2 font-semibold text-neutral-900">{product.color}</span>
                  </div>
                )}
                {visibleSpecs.map(([key, value]) => (
                    <div key={key} className="grid grid-cols-3 p-3.5">
                      <span className="font-medium text-neutral-500">{key}</span>
                      <span className="col-span-2 font-semibold text-neutral-900">{String(value)}</span>
                    </div>
                  ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
