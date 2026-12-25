const SORTS = ['price_asc', 'price_desc', 'name', 'newest'];
export const MAX_TEXT = 100; // same limit as the backend
const MAX_ID = 2147483647; // PostgreSQL INTEGER

/**
 * Turn whatever is in the address bar into a query the backend accepts.
 * @param {Record<string, string | string[] | undefined>} query
 */
export function parseCatalogQuery(query) {
  /** @param {string} name */
  const text = (name) => {
    const value = query[name];
    return (Array.isArray(value) ? value[0] : value)?.trim().slice(0, MAX_TEXT) || undefined;
  };
  /** @param {string} name @param {number} fallback @param {number} max */
  const count = (name, fallback, max) => {
    const value = Math.floor(Number(text(name)));
    return value >= 1 ? Math.min(value, max) : fallback;
  };
  /** @param {string} name */
  const flag = (name) => (text(name) === 'true' ? true : undefined);
  const sort = text('sort');

  return {
    page: count('page', 1, 1000000),
    limit: count('limit', 12, 100),
    category: text('category'),
    room: text('room'),
    sub_category: text('sub_category'),
    search: text('search'),
    sort: sort && SORTS.includes(sort) ? sort : undefined,
    featured: flag('featured'),
    new_arrival: flag('new_arrival'),
    best_seller: flag('best_seller'),
    in_stock: flag('in_stock'),
  };
}

/** @param {string} id */
export function isProductId(id) {
  return /^\d{1,10}$/.test(id) && Number(id) >= 1 && Number(id) <= MAX_ID;
}

/**
 * Whole-number discount to show, or 0 when there is nothing worth showing.
 * @param {number} price @param {number} originalPrice
 */
export function discountPercent(price, originalPrice) {
  if (!(price > 0 && originalPrice > price)) return 0;
  return Math.min(99, Math.round((1 - price / originalPrice) * 100));
}
