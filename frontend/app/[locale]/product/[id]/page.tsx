import { notFound } from "next/navigation";
import { getProductById } from "@/lib/api";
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

  return <ProductDetailClient product={product} />;
}
