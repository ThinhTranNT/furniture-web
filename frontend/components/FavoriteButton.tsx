"use client";

import { useEffect, useState } from "react";
import { Heart } from "lucide-react";
import { useTranslations } from "next-intl";

const STORAGE_KEY = "favorite-products";

function getFavorites() {
  try {
    const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    return Array.isArray(value) ? value.filter(Number.isInteger) as number[] : [];
  } catch {
    return [];
  }
}

export default function FavoriteButton({ productId }: { productId: number }) {
  const t = useTranslations("product");
  const [isFavorite, setIsFavorite] = useState(false);

  useEffect(() => {
    setIsFavorite(getFavorites().includes(productId));
  }, [productId]);

  function toggleFavorite() {
    const favorites = getFavorites();
    const next = favorites.includes(productId)
      ? favorites.filter((id) => id !== productId)
      : [...favorites, productId];

    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      setIsFavorite(!isFavorite);
    } catch {
      // Storage can be unavailable in private/restricted browser modes.
    }
  }

  const label = t(isFavorite ? "remove_favorite" : "add_favorite");

  return (
    <button
      type="button"
      onClick={toggleFavorite}
      aria-label={label}
      aria-pressed={isFavorite}
      title={label}
      className="inline-flex size-10 items-center justify-center rounded-full border border-neutral-200 bg-white/95 text-neutral-600 shadow-sm transition hover:scale-105 hover:text-rose-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-rose-500"
    >
      <Heart className={`size-5 ${isFavorite ? "fill-rose-500 text-rose-500" : ""}`} />
    </button>
  );
}
