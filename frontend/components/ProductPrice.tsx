"use client";

import { useTranslations } from "next-intl";
import { formatUSD } from "@/lib/format";

export default function ProductPrice({
  price,
  originalPrice,
  priceOnRequest = false,
  size = "card",
  showLabel = true,
}: {
  price: number | string;
  originalPrice?: number | string | null;
  priceOnRequest?: boolean;
  size?: "card" | "detail";
  showLabel?: boolean;
}) {
  const t = useTranslations("product");
  const current = Number(price);
  const catalog = Number(originalPrice);
  const discounted = !priceOnRequest && current > 0 && catalog > current;
  const discountPercent = discounted ? Math.round((1 - current / catalog) * 100) : 0;
  const priceClass = size === "detail" ? "text-2xl sm:text-3xl" : "text-lg";

  return (
    <div className="flex flex-col">
      {showLabel && (
        <span className="text-[10px] font-medium uppercase tracking-wider text-neutral-400">
          {t("price_label")}
        </span>
      )}
      {discounted && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm text-neutral-400 line-through">{formatUSD(originalPrice)}</span>
          <span className="rounded-md bg-rose-100 px-1.5 py-0.5 text-[10px] font-bold text-rose-700">
            -{discountPercent}%
          </span>
        </div>
      )}
      <span className={`${priceClass} font-extrabold ${discounted ? "text-rose-600" : "text-neutral-900"}`}>
        {priceOnRequest ? t("contact") : formatUSD(price, t("contact"))}
      </span>
    </div>
  );
}
