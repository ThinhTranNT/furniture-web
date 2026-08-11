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

export interface Product {
  id: number;
  name: string;
  slug: string;
  description?: string | null;
  price: number;
  original_price?: number | null;
  category_id?: number | null;
  sub_category?: string | null;
  in_stock: boolean;
  is_new: boolean;
  is_featured: boolean;
  is_best_seller: boolean;
  rating: number;
  dimensions?: string | null;
  material?: string | null;
  color?: string | null;
  specs?: Record<string, any> | null;
  created_at: string;
  updated_at: string;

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
}
