import { Suspense } from "react";
import ProductsClient from "./ProductsClient";
import ProductSkeleton from "@/components/ProductSkeleton";
import { ProductQueryParams } from "@/types/product";
import { getProducts } from "@/lib/api";

export const revalidate = 0;

interface ProductsPageProps {
  params: { locale: string };
  searchParams: {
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
  };
}

export default async function ProductsPage({ params: { locale }, searchParams }: ProductsPageProps) {
  const initialParams: ProductQueryParams = {
    page: searchParams.page ? Number(searchParams.page) : 1,
    limit: searchParams.limit ? Number(searchParams.limit) : 12,
    category: searchParams.category,
    room: searchParams.room,
    sub_category: searchParams.sub_category,
    search: searchParams.search,
    sort: searchParams.sort as any,
    featured: searchParams.featured === "true" ? true : undefined,
    new_arrival: searchParams.new_arrival === "true" ? true : undefined,
    best_seller: searchParams.best_seller === "true" ? true : undefined,
    in_stock: searchParams.in_stock === "true" ? true : undefined,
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
