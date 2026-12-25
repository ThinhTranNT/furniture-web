import type { MetadataRoute } from "next";
import { headers } from "next/headers";
import { defaultLocale, locales } from "@/i18n/routing";
import { getProducts } from "@/lib/api";
import { requestOrigin } from "@/lib/contact-links.mjs";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const origin = requestOrigin(await headers());
  const entries = (path: string, lastModified?: string) =>
    locales.map((locale) => ({
      url: `${origin}/${locale}${path}`,
      lastModified,
      alternates: {
        languages: {
          ...Object.fromEntries(locales.map((code) => [code, `${origin}/${code}${path}`])),
          "x-default": `${origin}/${defaultLocale}${path}`,
        },
      },
    }));

  const urls = ["", "/products", "/interior-design", "/about"].flatMap((path) => entries(path));
  for (let page = 1, totalPages = 1; page <= totalPages; page++) {
    const result = await getProducts({ page, limit: 100 });
    totalPages = result.total_pages;
    urls.push(...result.items.flatMap((product) => entries(`/product/${product.id}`, product.updated_at)));
  }
  return urls;
}
