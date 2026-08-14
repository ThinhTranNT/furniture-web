"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Heart, Trash2 } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { getProductById } from "@/lib/api";
import {
  clearFavoriteProducts,
  FAVORITES_CHANGED_EVENT,
  getFavoriteProductIds,
} from "@/lib/favorites";
import { Product } from "@/types/product";
import ProductGrid from "@/components/ProductGrid";
import ProductSkeleton from "@/components/ProductSkeleton";
import ErrorState from "@/components/ErrorState";

export default function FavoritesPage() {
  const t = useTranslations("favorites");
  const locale = useLocale();
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  const loadFavorites = useCallback(async () => {
    const ids = getFavoriteProductIds();
    setLoading(true);
    setError(false);

    try {
      const results = await Promise.all(ids.map((id) => getProductById(id, locale)));
      setProducts(results.filter((product): product is Product => product !== null));
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }, [locale]);

  useEffect(() => {
    loadFavorites();
    window.addEventListener(FAVORITES_CHANGED_EVENT, loadFavorites);
    window.addEventListener("storage", loadFavorites);
    return () => {
      window.removeEventListener(FAVORITES_CHANGED_EVENT, loadFavorites);
      window.removeEventListener("storage", loadFavorites);
    };
  }, [loadFavorites]);

  function clearAll() {
    if (window.confirm(t("clear_confirm"))) clearFavoriteProducts();
  }

  return (
    <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="mb-2 flex items-center gap-2 text-rose-600">
            <Heart className="size-5 fill-current" />
            <span className="text-sm font-semibold uppercase tracking-wider">{t("badge")}</span>
          </div>
          <h1 className="text-3xl font-bold text-neutral-900 sm:text-4xl">{t("title")}</h1>
          <p className="mt-2 text-sm text-neutral-500">{t("count", { count: products.length })}</p>
        </div>

        {products.length > 0 && !loading && (
          <div className="flex flex-wrap gap-2">
            <Link
              href={`/${locale}/products`}
              className="rounded-xl bg-neutral-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-neutral-800"
            >
              {t("browse_products")}
            </Link>
            <button
              type="button"
              onClick={clearAll}
              className="inline-flex items-center gap-2 rounded-xl border border-rose-200 px-4 py-2.5 text-sm font-semibold text-rose-700 transition hover:bg-rose-50"
            >
              <Trash2 className="size-4" />
              {t("clear_all")}
            </button>
          </div>
        )}
      </div>

      {loading ? (
        <ProductSkeleton count={4} />
      ) : error ? (
        <ErrorState onRetry={loadFavorites} message={t("load_error")} />
      ) : products.length > 0 ? (
        <ProductGrid products={products} />
      ) : (
        <div className="mx-auto my-12 max-w-lg rounded-2xl border border-neutral-200 bg-white p-12 text-center shadow-sm">
          <div className="mx-auto flex size-16 items-center justify-center rounded-full bg-rose-50 text-rose-500">
            <Heart className="size-8" />
          </div>
          <h2 className="mt-5 text-lg font-semibold text-neutral-900">{t("empty_title")}</h2>
          <p className="mt-2 text-sm leading-relaxed text-neutral-500">{t("empty_description")}</p>
          <Link
            href={`/${locale}/products`}
            className="mt-6 inline-flex rounded-xl bg-neutral-900 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-neutral-800"
          >
            {t("browse_products")}
          </Link>
        </div>
      )}
    </main>
  );
}
