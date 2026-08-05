import { notFound } from "next/navigation";
import { getProductById, getProducts } from "@/lib/api";
import { Product } from "@/types/product";
import ProductDetailClient from "./ProductDetailClient";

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

  const category = product.category_slug || product.category?.slug;
  const room = product.room_slugs?.[0] || product.rooms?.[0]?.slug;
  let relatedProducts: Product[] = [];

  if (category || room) {
    try {
      const related = await getProducts({ limit: 5, ...(category ? { category } : { room }) });
      relatedProducts = related.items.filter((item) => item.id !== product.id).slice(0, 4);
    } catch (error) {
      console.error("Failed to load related products:", error);
    }
  }

  return <ProductDetailClient product={product} relatedProducts={relatedProducts} />;
}
