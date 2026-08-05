export const FAVORITES_CHANGED_EVENT = "favorites-changed";

const STORAGE_KEY = "favorite-products";

export function getFavoriteProductIds(): number[] {
  try {
    const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    return Array.isArray(value) ? Array.from(new Set(value.filter(Number.isInteger))) : [];
  } catch {
    return [];
  }
}

export function toggleFavoriteProduct(productId: number): boolean | null {
  const favorites = getFavoriteProductIds();
  const isFavorite = !favorites.includes(productId);
  const next = isFavorite
    ? [...favorites, productId]
    : favorites.filter((id) => id !== productId);

  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    window.dispatchEvent(new Event(FAVORITES_CHANGED_EVENT));
    return isFavorite;
  } catch {
    return null;
  }
}

export function clearFavoriteProducts() {
  try {
    localStorage.removeItem(STORAGE_KEY);
    window.dispatchEvent(new Event(FAVORITES_CHANGED_EVENT));
  } catch {
    // Storage can be unavailable in private/restricted browser modes.
  }
}
