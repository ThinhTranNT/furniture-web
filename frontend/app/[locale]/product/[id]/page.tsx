import type { Metadata } from "next";
import { headers } from "next/headers";
import { notFound } from "next/navigation";
import { cache } from "react";
import { getTranslations } from "next-intl/server";
import { getProductById, getProducts } from "@/lib/api";
import { isProductId } from "@/lib/catalog-params.mjs";
import { pageLinks } from "@/lib/metadata";
import { requestOrigin } from "@/lib/contact-links.mjs";
import { Product } from "@/types/product";
import ProductDetailClient from "./ProductDetailClient";

export const revalidate = 0;
const getProduct = cache((id: string, locale: string) => (isProductId(id) ? getProductById(id, locale) : null));

interface ProductDetailPageProps {
  params: Promise<{
    id: string;
    locale: string;
  }>;
}

function productLocale(locale: string) {
  return locale === "en" || locale === "km" ? locale : "vi";
}

export async function generateMetadata({ params }: ProductDetailPageProps): Promise<Metadata> {
  const { id, locale } = await params;
  const product = await getProduct(id, productLocale(locale));
  if (!product) {
    const t = await getTranslations({ locale, namespace: "empty" });
    return { title: `${t("title")} | GOLDEN OCEAN` };
  }
  const title = product.seo_title || `${product.name} | GOLDEN OCEAN`;
  const description = product.seo_description || product.short_description || product.description || undefined;
  return {
    title,
    description,
    alternates: pageLinks(locale, `/product/${product.id}`),
    openGraph: { siteName: "GOLDEN OCEAN", title, description, images: [product.primary_image_url] },
  };
}

export default async function ProductDetailPage({ params }: ProductDetailPageProps) {
  const { id, locale: requestedLocale } = await params;
  const locale = productLocale(requestedLocale);
  const product = await getProduct(id, locale);

  if (!product) {
    notFound();
  }

  const category = product.category_slug || product.category?.slug;
  const room = product.room_slugs?.[0] || product.rooms?.[0]?.slug;
  let relatedProducts: Product[] = [];

  if (category || room) {
    try {
      const related = await getProducts({ limit: 5, locale, ...(category ? { category } : { room }) });
      relatedProducts = related.items.filter((item) => item.id !== product.id).slice(0, 4);
    } catch (error) {
      console.error("Failed to load related products:", error);
    }
  }

  // Built on the server so the HTML and the hydrated page carry the same link.
  const productUrl = `${requestOrigin(await headers())}/${locale}/product/${product.id}`;

  return <ProductDetailClient product={product} productUrl={productUrl} relatedProducts={relatedProducts} />;
}
