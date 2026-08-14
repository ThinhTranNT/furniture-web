import { Product, ProductListResponse, ProductQueryParams, Category, Room } from "@/types/product";

function getApiBaseUrl(): string {
  const isServer = typeof window === "undefined";
  if (isServer) {
    return (
      process.env.INTERNAL_API_URL ||
      process.env.NEXT_PUBLIC_API_URL ||
      "http://backend:8000"
    );
  }
  return process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
}

function buildQueryString(params: ProductQueryParams): string {
  const query = new URLSearchParams();

  if (params.page !== undefined && params.page > 0) {
    query.set("page", params.page.toString());
  }
  if (params.limit !== undefined && params.limit > 0) {
    query.set("limit", params.limit.toString());
  }
  if (params.category && params.category.trim() !== "") {
    query.set("category", params.category.trim());
  }
  if (params.room && params.room.trim() !== "") {
    query.set("room", params.room.trim());
  }
  if (params.sub_category && params.sub_category.trim() !== "") {
    query.set("sub_category", params.sub_category.trim());
  }
  if (params.search && params.search.trim() !== "") {
    query.set("search", params.search.trim());
  }
  if (params.sort && params.sort.trim() !== "") {
    query.set("sort", params.sort.trim());
  }
  if (params.featured !== undefined) {
    query.set("featured", params.featured ? "true" : "false");
  }
  if (params.new_arrival !== undefined) {
    query.set("new_arrival", params.new_arrival ? "true" : "false");
  }
  if (params.best_seller !== undefined) {
    query.set("best_seller", params.best_seller ? "true" : "false");
  }
  if (params.in_stock !== undefined) {
    query.set("in_stock", params.in_stock ? "true" : "false");
  }
  if (params.locale) {
    query.set("lang", params.locale);
  }

  const queryString = query.toString();
  return queryString ? `?${queryString}` : "";
}

export async function getProducts(params: ProductQueryParams = {}): Promise<ProductListResponse> {
  const apiBaseUrl = getApiBaseUrl();
  const queryString = buildQueryString(params);
  const url = `${apiBaseUrl}/api/products${queryString}`;

  const res = await fetch(url, {
    cache: "no-store",
  });

  if (!res.ok) {
    throw new Error(`Failed to fetch products: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

export async function getProductById(id: number | string, locale?: string): Promise<Product | null> {
  const apiBaseUrl = getApiBaseUrl();
  const url = `${apiBaseUrl}/api/products/${id}${locale ? `?lang=${encodeURIComponent(locale)}` : ""}`;

  const res = await fetch(url, {
    cache: "no-store",
  });

  if (res.status === 404) {
    return null;
  }

  if (!res.ok) {
    throw new Error(`Failed to fetch product details for ID ${id}: ${res.status}`);
  }

  return res.json();
}

export async function getCategories(): Promise<Category[]> {
  const apiBaseUrl = getApiBaseUrl();
  const res = await fetch(`${apiBaseUrl}/api/categories`, { cache: "no-store" });
  if (!res.ok) return [];
  return res.json();
}

export async function getRooms(): Promise<Room[]> {
  const apiBaseUrl = getApiBaseUrl();
  const res = await fetch(`${apiBaseUrl}/api/rooms`, { cache: "no-store" });
  if (!res.ok) return [];
  return res.json();
}
