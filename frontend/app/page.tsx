import HeroSection from "@/components/HeroSection";
import RoomSection from "@/components/RoomSection";
import CategorySection from "@/components/CategorySection";
import ProductGrid from "@/components/ProductGrid";
import { getProducts } from "@/lib/api";
import { Product } from "@/types/product";
import { Sparkles, ArrowRight } from "lucide-react";
import Link from "next/link";

export const revalidate = 0;

export default async function HomePage() {
  let featuredProducts: Product[] = [];
  try {
    const data = await getProducts({ featured: true, limit: 8 });
    featuredProducts = data.items;
  } catch (error) {
    console.error("Failed to load featured products:", error);
  }

  return (
    <div className="space-y-12">
      {/* Hero Banner Section */}
      <HeroSection />

      {/* Featured Products Section */}
      <section className="py-12 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div className="space-y-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-widest text-brand-600">
              <Sparkles className="w-3.5 h-3.5" />
              Nổi Bật
            </span>
            <h2 className="text-3xl sm:text-4xl font-light tracking-tight text-neutral-900">
              Sản Phẩm <span className="font-semibold">Nổi Bật Nhất</span>
            </h2>
          </div>

          <Link
            href="/products?featured=true"
            className="inline-flex items-center gap-2 text-sm font-semibold text-neutral-700 hover:text-brand-600 transition-colors group"
          >
            <span>Xem tất cả sản phẩm nổi bật</span>
            <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </Link>
        </div>

        {featuredProducts.length > 0 ? (
          <ProductGrid products={featuredProducts} />
        ) : (
          <div className="text-center py-12 text-neutral-400 font-light">
            Đang cập nhật danh sách sản phẩm nổi bật...
          </div>
        )}
      </section>

      {/* Room Spaces Section */}
      <RoomSection />

      {/* Category Section */}
      <CategorySection />
    </div>
  );
}
