export interface Category {
  id: number;
  name: string;
  slug: string;
  icon?: string | null;
  description?: string | null;
  display_order: number;
}

export interface Room {
  id: number;
  name: string;
  slug: string;
  icon?: string | null;
  description?: string | null;
  display_order: number;
}

export interface ProductImage {
  id: number;
  image_url: string;
  is_primary: boolean;
  display_order: number;
}

export type LanguageCode = "vi" | "en" | "km";

export interface ProductTranslation {
  name?: string | null;
  description?: string | null;
  short_description?: string | null;
  material?: string | null;
  color?: string | null;
  dimensions_text?: string | null;
  seo_title?: string | null;
  seo_description?: string | null;
  specs?: Record<string, any> | null;
}

export interface Product {
  id: number;
  sku?: string | null;
  name: string;
  slug: string;
  description?: string | null;
  short_description?: string | null;
  price: number;
  original_price?: number | null;
  category_id?: number | null;
  sub_category?: string | null;
  in_stock: boolean;
  price_on_request: boolean;
  is_new: boolean;
  is_featured: boolean;
  is_best_seller: boolean;
  rating: number;
  dimensions?: string | null;
  material?: string | null;
  color?: string | null;
  specs?: Record<string, any> | null;
  seo_title?: string | null;
  seo_description?: string | null;
  requested_language: LanguageCode;
  language_code: LanguageCode;
  is_fallback: boolean;
  translations?: Partial<Record<LanguageCode, ProductTranslation>>;
  created_at: string;
  updated_at: string;
  // Admin only
  is_hidden?: boolean;
  trashed_at?: string | null;

  // Relational objects
  category?: Category | null;
  rooms: Room[];
  images: ProductImage[];

  // Flat helper fields from API
  category_name?: string | null;
  category_slug?: string | null;
  room_slugs: string[];
  primary_image_url: string;
}

export interface ProductListResponse {
  items: Product[];
  total_items: number;
  page: number;
  limit: number;
  total_pages: number;
}

export interface ProductQueryParams {
  page?: number;
  limit?: number;
  category?: string;
  room?: string;
  sub_category?: string;
  search?: string;
  sort?: string;
  featured?: boolean;
  new_arrival?: boolean;
  best_seller?: boolean;
  in_stock?: boolean;
  locale?: LanguageCode;
  /** Admin only */
  status?: string;
}

export type BulkAction = 'hide' | 'show' | 'trash' | 'category' | 'discount' | 'undo_discount' | 'restore' | 'erase';

export interface BulkRequest {
  action: BulkAction;
  ids?: number[];
  filter?: Record<string, string>;
  category_id?: number | null;
  percent?: number;
}

export interface BulkPreview {
  selected: number;
  /** How many will really change. */
  count: number;
  notes: string[];
  products: { id: number; name: string; sku: string | null }[];
  cleared: { id: number; name: string; sub_category: string }[];
  cleared_count: number;
  examples: { id: number; name: string; prices: { label: string; old: number; new: number; original: number | null }[] }[];
  /** Missing when there is nothing to change. */
  fingerprint: string | null;
}

export type ExcelAction = 'import' | 'delete';

export interface ExcelCounts {
  add: number;
  update: number;
  same: number;
  delete: number;
}

export interface ExcelPreview {
  counts: ExcelCounts & { not_found: number; errors: number };
  total_products: number;
  example_rows: number[];
  errors: { row: number | null; column: string; message: string }[];
  warnings: string[];
  not_found: { row: number; key: string; value: string }[];
  /** Trashed products that the file refers to; they block the import until restored. */
  in_trash: { id: number; name: string; sku: string | null }[];
  items: {
    row: number;
    action: 'add' | 'update' | 'delete';
    id: number | null;
    sku: string | null;
    name: string;
    changes: { field: string; old: string; new: string }[];
  }[];
  /** Missing when there are errors or nothing to write. */
  fingerprint: string | null;
}

export interface PhotoMatches {
  items: {
    status: 'matched' | 'unmatched' | 'ambiguous' | 'in_trash';
    sku: string | null;
    /** -1 when the file name has no number. */
    order: number;
    message: string;
    product_id: number | null;
    product_name: string;
    image_count: number;
  }[];
  /** Why photos cannot be stored at the moment, or ''. */
  storage_problem: string;
}
