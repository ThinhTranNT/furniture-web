"use client";

import { useState, useEffect } from "react";
import { useRouter, usePathname, useSearchParams } from "next/navigation";
import { ProductListResponse, ProductQueryParams } from "@/types/product";
import { getProducts } from "@/lib/api";
import ProductGrid from "@/components/ProductGrid";
import ProductFilters from "@/components/ProductFilters";
import ProductTabs, { TabType } from "@/components/ProductTabs";
import Pagination from "@/components/Pagination";
import ProductSkeleton from "@/components/ProductSkeleton";
import EmptyState from "@/components/EmptyState";
import ErrorState from "@/components/ErrorState";
import { CATEGORIES } from "@/lib/constants";
import { useTranslations } from "next-intl";

interface ProductsClientProps {
  initialData?: ProductListResponse | null;
  initialParams: ProductQueryParams;
}

export default function ProductsClient({
  initialData,
  initialParams,
}: ProductsClientProps) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const tProduct = useTranslations("product");
  const tFilters = useTranslations("filters");
  const tCat = useTranslations("categories");
  const tRooms = useTranslations("rooms");
  const tSub = useTranslations("sub_categories");

  const [data, setData] = useState<ProductListResponse | null>(initialData || null);
  const [loading, setLoading] = useState(!initialData);
  const [error, setError] = useState<string | null>(null);

  // Compute current active tab from query params
  const getActiveTabFromParams = (): TabType => {
    if (searchParams.get("featured") === "true") return "featured";
    if (searchParams.get("best_seller") === "true") return "best_seller";
    if (searchParams.get("sort") === "newest") return "newest";
    return "all";
  };

  const activeTab = getActiveTabFromParams();

  // Helper to sync query object to URL searchParams
  const updateUrl = (newParams: Record<string, string | undefined>) => {
    const current = new URLSearchParams(Array.from(searchParams.entries()));

    Object.entries(newParams).forEach(([key, val]) => {
      if (val === undefined || val === null || val === "") {
        current.delete(key);
      } else {
        current.set(key, val);
      }
    });

    const search = current.toString();
    const query = search ? `?${search}` : "";
    router.push(`${pathname}${query}`, { scroll: false });
  };

  // Fetch data whenever URL searchParams change
  useEffect(() => {
    let isMounted = true;
    const fetchCatalog = async () => {
      setLoading(true);
      setError(null);

      const queryParams: ProductQueryParams = {
        page: Number(searchParams.get("page")) || 1,
        limit: Number(searchParams.get("limit")) || 12,
        category: searchParams.get("category") || undefined,
        room: searchParams.get("room") || undefined,
        sub_category: searchParams.get("sub_category") || undefined,
        search: searchParams.get("search") || undefined,
        sort: (searchParams.get("sort") as any) || undefined,
        featured: searchParams.get("featured") === "true" ? true : undefined,
        best_seller: searchParams.get("best_seller") === "true" ? true : undefined,
        in_stock: searchParams.get("in_stock") === "true" ? true : undefined,
      };

      try {
        const res = await getProducts(queryParams);
        if (isMounted) {
          setData(res);
        }
      } catch (err: any) {
        if (isMounted) {
          setError(err.message || "Failed to load product catalog");
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    fetchCatalog();

    return () => {
      isMounted = false;
    };
  }, [searchParams]);

  // Tab change handler
  const handleTabChange = (tab: TabType) => {
    const updates: Record<string, string | undefined> = {
      page: "1", // reset to page 1 on tab change
    };

    if (tab === "all") {
      updates.featured = undefined;
      updates.best_seller = undefined;
      if (searchParams.get("sort") === "newest") {
        updates.sort = undefined;
      }
    } else if (tab === "featured") {
      updates.featured = "true";
      updates.best_seller = undefined;
    } else if (tab === "best_seller") {
      updates.best_seller = "true";
      updates.featured = undefined;
    } else if (tab === "newest") {
      updates.sort = "newest";
      updates.featured = undefined;
      updates.best_seller = undefined;
    }

    updateUrl(updates);
  };

  // Filter change handler
  const handleFilterChange = (filters: {
    search?: string;
    category?: string;
    room?: string;
    sub_category?: string;
    sort?: string;
  }) => {
    updateUrl({
      ...filters,
      page: "1", // reset to page 1 on major filter change
    });
  };

  // Page change handler
  const handlePageChange = (newPage: number) => {
    updateUrl({ page: newPage.toString() });
  };

  // Reset all filters
  const handleResetFilters = () => {
    router.push(pathname, { scroll: false });
  };

  // Active filter breadcrumb header calculation
  const roomFilter = searchParams.get("room");
  const categoryFilter = searchParams.get("category");
  const subCategoryFilter = searchParams.get("sub_category");

  // Format Category display title using slug
  const getCategoryLabel = (catSlug: string) => {
    if (tCat.has(catSlug)) {
      return tCat(catSlug);
    }
    const found = CATEGORIES.find((c) => c.slug.toLowerCase() === catSlug.toLowerCase());
    return found ? found.label : catSlug;
  };

  return (
    <div className="space-y-8">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-neutral-200/80 pb-6">
        <div className="space-y-1.5">
          <h1 className="text-3xl sm:text-4xl font-light tracking-tight text-neutral-900">
            {tProduct("list_title")}{" "}
            <span className="font-semibold">{tProduct("list_title_highlight")}</span>
          </h1>
          <p className="text-sm text-neutral-500 font-light">
            {roomFilter && (
              <span>
                {tFilters("room")}:{" "}
                <strong className="text-neutral-900">
                  {tRooms.has(roomFilter) ? tRooms(roomFilter) : roomFilter}
                </strong>
              </span>
            )}
            {categoryFilter && (
              <span>
                {" "}
                {tFilters("category")}: <strong className="text-neutral-900">{getCategoryLabel(categoryFilter)}</strong>
              </span>
            )}
            {subCategoryFilter && (
              <span>
                {" "}
                {tFilters("sub_category")}:{" "}
                <strong className="text-neutral-900">
                  {tSub.has(subCategoryFilter) ? tSub(subCategoryFilter) : subCategoryFilter}
                </strong>
              </span>
            )}
            {!roomFilter && !categoryFilter && !subCategoryFilter && (
              <span>{tProduct("list_subtitle")}</span>
            )}
          </p>
        </div>

        {/* Header Search Bar */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const form = e.currentTarget;
            const searchInput = (form.elements.namedItem("search") as HTMLInputElement).value;
            handleFilterChange({
              search: searchInput,
              category: categoryFilter || undefined,
              room: roomFilter || undefined,
              sub_category: subCategoryFilter || undefined,
              sort: searchParams.get("sort") || undefined,
            });
          }}
          className="relative w-full md:w-80"
        >
          <input
            type="text"
            name="search"
            defaultValue={searchParams.get("search") || ""}
            placeholder={tFilters("search_placeholder")}
            className="w-full pl-9 pr-20 py-2.5 bg-neutral-50 hover:bg-neutral-100/80 focus:bg-white border border-neutral-200 focus:border-neutral-900 rounded-xl text-xs font-medium text-neutral-900 placeholder:text-neutral-400 outline-none transition-all shadow-sm"
          />
          <svg
            className="w-4 h-4 text-neutral-400 absolute left-3 top-1/2 -translate-y-1/2"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="2"
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
            />
          </svg>
          <button
            type="submit"
            className="absolute right-1.5 top-1/2 -translate-y-1/2 px-3 py-1 bg-neutral-900 hover:bg-neutral-800 text-white text-[11px] font-semibold rounded-lg transition-colors"
          >
            {tFilters("search_button")}
          </button>
        </form>
      </div>

      {/* Filter Bar Component */}
      <ProductFilters
        initialSearch={searchParams.get("search") || ""}
        initialCategory={searchParams.get("category") || ""}
        initialRoom={searchParams.get("room") || ""}
        initialSubCategory={searchParams.get("sub_category") || ""}
        initialSort={searchParams.get("sort") || ""}
        onFilterChange={handleFilterChange}
        onResetFilters={handleResetFilters}
      />

      {/* Product Tabs */}
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <ProductTabs activeTab={activeTab} onTabChange={handleTabChange} />

        {data && !loading && (
          <span className="text-xs text-neutral-500 font-medium">
            {tProduct("found_count", { count: data.total_items })}
          </span>
        )}
      </div>

      {/* Dynamic Content States */}
      {loading ? (
        <ProductSkeleton count={12} />
      ) : error ? (
        <ErrorState message={error} onRetry={() => router.refresh()} />
      ) : !data || data.items.length === 0 ? (
        <EmptyState onResetFilters={handleResetFilters} />
      ) : (
        <div className="space-y-10">
          <ProductGrid products={data.items} />

          <Pagination
            currentPage={data.page}
            totalPages={data.total_pages}
            totalItems={data.total_items}
            onPageChange={handlePageChange}
          />
        </div>
      )}
    </div>
  );
}
