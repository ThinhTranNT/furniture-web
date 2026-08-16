import { Suspense } from "react";
import ProductsClient from "./ProductsClient";
import ProductSkeleton from "@/components/ProductSkeleton";
import { ProductQueryParams } from "@/types/product";
import { getProducts } from "@/lib/api";

export const revalidate = 0;

interface ProductsPageProps {
  params: Promise<{ locale: string }>;
  searchParams: Promise<{
    page?: string;
    limit?: string;
    category?: string;
    room?: string;
    sub_category?: string;
    search?: string;
    sort?: string;
    featured?: string;
    new_arrival?: string;
    best_seller?: string;
    in_stock?: string;
  }>;
}

export default async function ProductsPage({ params, searchParams }: ProductsPageProps) {
  const { locale } = await params;
  const query = await searchParams;
  const initialParams: ProductQueryParams = {
    page: query.page ? Number(query.page) : 1,
    limit: query.limit ? Number(query.limit) : 12,
    category: query.category,
    room: query.room,
    sub_category: query.sub_category,
    search: query.search,
    sort: query.sort as any,
    featured: query.featured === "true" ? true : undefined,
    new_arrival: query.new_arrival === "true" ? true : undefined,
    best_seller: query.best_seller === "true" ? true : undefined,
    in_stock: query.in_stock === "true" ? true : undefined,
    locale: locale === "en" || locale === "km" ? locale : "vi",
  };

  let initialData = null;
  try {
    initialData = await getProducts(initialParams);
  } catch (error) {
    console.error("Server-side fetch error in ProductsPage:", error);
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <Suspense fallback={<ProductSkeleton count={12} />}>
        <ProductsClient initialData={initialData} initialParams={initialParams} />
      </Suspense>
    </div>
  );
}
