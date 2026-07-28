import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getProductById } from "@/lib/api";
import { formatVND, getRoomLabel, getSubCategoryLabel } from "@/lib/format";
import { ArrowLeft, CheckCircle2, XCircle, Sparkles, Flame, Tag } from "lucide-react";

export const revalidate = 0;

interface ProductDetailPageProps {
  params: {
    id: string;
  };
}

export default async function ProductDetailPage({ params }: ProductDetailPageProps) {
  const product = await getProductById(params.id);

  if (!product) {
    notFound();
  }

  const primaryImage =
    product.primary_image_url ||
    (product.images && product.images.length > 0 ? product.images[0].image_url : "") ||
    "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=800&q=80";

  const categoryName = product.category_name || product.category?.name || "Nội thất";

  const roomItems =
    product.rooms && product.rooms.length > 0
      ? product.rooms.map((r) => ({ slug: r.slug, name: r.name }))
      : product.room_slugs && product.room_slugs.length > 0
      ? product.room_slugs.map((slug) => ({ slug, name: getRoomLabel(slug) }))
      : [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-12">
      {/* Back Button */}
      <div>
        <Link
          href="/products"
          className="inline-flex items-center gap-2 text-sm font-semibold text-neutral-600 hover:text-neutral-900 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Quay lại danh sách sản phẩm</span>
        </Link>
      </div>

      {/* Product Detail Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 xl:gap-14 items-start">
        {/* Left: Image Showcase */}
        <div className="lg:col-span-7 space-y-4">
          <div className="relative w-full aspect-[4/3] rounded-3xl overflow-hidden bg-neutral-100 border border-neutral-200/80 shadow-sm">
            <Image
              src={primaryImage}
              alt={product.name}
              fill
              priority
              sizes="(max-width: 1024px) 100vw, 60vw"
              className="object-cover object-center"
            />

            {/* Badges Overlay */}
            <div className="absolute top-4 left-4 flex flex-wrap gap-2 pointer-events-none">
              {product.is_featured && (
                <span className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold uppercase tracking-wider bg-brand-600 text-white rounded-lg shadow-sm">
                  <Sparkles className="w-3.5 h-3.5" />
                  Nổi bật
                </span>
              )}
              {product.is_best_seller && (
                <span className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold uppercase tracking-wider bg-amber-500 text-white rounded-lg shadow-sm">
                  <Flame className="w-3.5 h-3.5" />
                  Bán chạy
                </span>
              )}
            </div>
          </div>

          {/* Multiple Additional Images Gallery */}
          {product.images && product.images.length > 1 && (
            <div className="grid grid-cols-4 gap-3 pt-2">
              {product.images.map((img) => (
                <div
                  key={img.id}
                  className="relative aspect-video rounded-xl overflow-hidden bg-neutral-100 border border-neutral-200"
                >
                  <Image
                    src={img.image_url}
                    alt={product.name}
                    fill
                    sizes="20vw"
                    className="object-cover hover:scale-105 transition-transform"
                  />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right: Product Info */}
        <div className="lg:col-span-5 space-y-8">
          <div className="space-y-4">
            {/* Category & Sub-category Badges */}
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="font-semibold text-brand-700 bg-brand-50 px-3 py-1 rounded-md border border-brand-200/60">
                {categoryName}
              </span>
              {product.sub_category && (
                <span className="font-medium text-neutral-600 bg-neutral-100 px-2.5 py-1 rounded-md">
                  {getSubCategoryLabel(product.sub_category)}
                </span>
              )}
            </div>

            {/* Title */}
            <h1 className="text-2xl sm:text-3xl font-bold text-neutral-900 leading-tight">
              {product.name}
            </h1>

            {/* Price */}
            <div className="p-4 rounded-2xl bg-neutral-100/70 border border-neutral-200/60 flex items-center justify-between">
              <div>
                <span className="text-xs uppercase tracking-wider text-neutral-400 font-medium block">
                  Giá catalog VNĐ
                </span>
                <span className="text-2xl sm:text-3xl font-extrabold text-neutral-900">
                  {formatVND(product.price)}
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
                    <span>Còn hàng</span>
                  </>
                ) : (
                  <>
                    <XCircle className="w-4 h-4 text-neutral-500" />
                    <span>Hết hàng</span>
                  </>
                )}
              </div>
            </div>

            {/* Description */}
            {product.description && (
              <p className="text-sm text-neutral-600 font-light leading-relaxed">
                {product.description}
              </p>
            )}
          </div>

          {/* Rooms Applied Tags */}
          {roomItems.length > 0 && (
            <div className="space-y-2">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-neutral-400">
                Không gian phù hợp
              </h4>
              <div className="flex flex-wrap gap-2">
                {roomItems.map((r) => (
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

          {/* Product Specifications Table */}
          {((product.dimensions || product.material || product.color) || (product.specs && Object.keys(product.specs).length > 0)) && (
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-neutral-900 flex items-center gap-2">
                <Tag className="w-4 h-4 text-brand-600" />
                <span>Thông số kỹ thuật</span>
              </h3>

              <div className="bg-white rounded-2xl border border-neutral-200 overflow-hidden divide-y divide-neutral-100 text-xs">
                {product.dimensions && (
                  <div className="grid grid-cols-3 p-3.5">
                    <span className="font-medium text-neutral-500">Kích thước</span>
                    <span className="col-span-2 font-semibold text-neutral-900">{product.dimensions}</span>
                  </div>
                )}
                {product.material && (
                  <div className="grid grid-cols-3 p-3.5">
                    <span className="font-medium text-neutral-500">Chất liệu</span>
                    <span className="col-span-2 font-semibold text-neutral-900">{product.material}</span>
                  </div>
                )}
                {product.color && (
                  <div className="grid grid-cols-3 p-3.5">
                    <span className="font-medium text-neutral-500">Màu sắc</span>
                    <span className="col-span-2 font-semibold text-neutral-900">{product.color}</span>
                  </div>
                )}
                {product.specs &&
                  Object.entries(product.specs).map(([key, value]) => (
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
