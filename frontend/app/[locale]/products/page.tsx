import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";
import ProductsClient from "./ProductsClient";
import { ProductListResponse } from "@/types/product";
import { getProducts } from "@/lib/api";
import { parseCatalogQuery } from "@/lib/catalog-params.mjs";
import { pageLinks } from "@/lib/metadata";

export const revalidate = 0;

interface ProductsPageProps {
  params: Promise<{ locale: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

export async function generateMetadata({ params, searchParams }: ProductsPageProps): Promise<Metadata> {
  const { locale } = await params;
  const { category, room, page } = parseCatalogQuery(await searchParams);
  const t = await getTranslations({ locale, namespace: "nav" });
  const tCategories = await getTranslations({ locale, namespace: "categories" });
  const tRooms = await getTranslations({ locale, namespace: "rooms" });

  const parts = [
    category && tCategories.has(category) && tCategories(category),
    room && tRooms.has(room) && tRooms(room),
    t("products"),
  ].filter(Boolean);
  // Searches, sorting and tabs are views of these same pages.
  const query = new URLSearchParams({
    ...(category && { category }),
    ...(room && { room }),
    ...(page > 1 && { page: String(page) }),
  }).toString();

  return {
    title: `${parts.join(" - ")} | GOLDEN OCEAN`,
    alternates: pageLinks(locale, `/products${query && `?${query}`}`),
  };
}

export default async function ProductsPage({ params, searchParams }: ProductsPageProps) {
  const { locale } = await params;
  const query = await searchParams;
  const filters = parseCatalogQuery(query);

  let data: ProductListResponse | null = null;
  try {
    data = await getProducts({ ...filters, locale: locale === "en" || locale === "km" ? locale : "vi" });
  } catch (error) {
    console.error("Server-side fetch error in ProductsPage:", error);
  }

  if (data && filters.page > data.total_pages) {
    const lastPage = new URLSearchParams(
      Object.entries(query).flatMap(([key, value]) => (value === undefined ? [] : [[key, [value].flat()[0]]])),
    );
    lastPage.set("page", String(data.total_pages));
    redirect(`/${locale}/products?${lastPage}`);
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <ProductsClient data={data} />
    </div>
  );
}
