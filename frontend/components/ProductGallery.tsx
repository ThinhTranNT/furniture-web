"use client";

import { useState } from "react";
import Image from "next/image";
import { Sparkles, Flame, Zap } from "lucide-react";
import { ProductImage } from "@/types/product";
import { useTranslations } from "next-intl";

interface ProductGalleryProps {
  productName: string;
  primaryImageUrl?: string | null;
  images?: ProductImage[];
  isNew?: boolean;
  isFeatured?: boolean;
  isBestSeller?: boolean;
}

export default function ProductGallery({
  productName,
  primaryImageUrl,
  images = [],
  isNew,
  isFeatured,
  isBestSeller,
}: ProductGalleryProps) {
  const t = useTranslations("product");

  const defaultImage =
    primaryImageUrl ||
    (images.length > 0 ? images[0].image_url : "") ||
    "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=800&q=80";

  const allImages: string[] = [];
  if (primaryImageUrl) {
    allImages.push(primaryImageUrl);
  }
  images.forEach((img) => {
    if (img.image_url && !allImages.includes(img.image_url)) {
      allImages.push(img.image_url);
    }
  });

  if (allImages.length === 0) {
    allImages.push(defaultImage);
  }

  const [selectedImage, setSelectedImage] = useState<string>(allImages[0]);

  return (
    <div className="space-y-4">
      {/* Khung ảnh chính lớn */}
      <div className="relative w-full aspect-[4/3] rounded-3xl overflow-hidden bg-neutral-100 border border-neutral-200/80 shadow-sm">
        <Image
          src={selectedImage}
          alt={productName}
          fill
          priority
          sizes="(max-width: 1024px) 100vw, 60vw"
          className="object-cover object-center transition-all duration-300"
        />

        {/* Badges Overlay */}
        <div className="absolute top-4 left-4 flex flex-wrap gap-2 pointer-events-none z-10">
          {isNew && (
            <span className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold uppercase tracking-wider bg-sky-500 text-white rounded-lg shadow-sm">
              <Zap className="w-3.5 h-3.5" />
              {t("new_arrival")}
            </span>
          )}
          {isFeatured && (
            <span className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold uppercase tracking-wider bg-brand-600 text-white rounded-lg shadow-sm">
              <Sparkles className="w-3.5 h-3.5" />
              {t("featured")}
            </span>
          )}
          {isBestSeller && (
            <span className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold uppercase tracking-wider bg-amber-500 text-white rounded-lg shadow-sm">
              <Flame className="w-3.5 h-3.5" />
              {t("best_seller")}
            </span>
          )}
        </div>
      </div>

      {/* Danh sách ảnh phụ dạng thumbnail có thể click chọn */}
      {allImages.length > 1 && (
        <div className="grid grid-cols-4 sm:grid-cols-5 gap-3 pt-2">
          {allImages.map((imgUrl, idx) => {
            const isSelected = selectedImage === imgUrl;
            return (
              <button
                key={idx}
                type="button"
                onClick={() => setSelectedImage(imgUrl)}
                className={`relative aspect-square rounded-xl overflow-hidden bg-neutral-100 border-2 transition-all duration-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-neutral-900 ${
                  isSelected
                    ? "border-brand-600 ring-2 ring-brand-600/30 scale-95 shadow-md"
                    : "border-neutral-200 hover:border-neutral-400 opacity-70 hover:opacity-100"
                }`}
              >
                <Image
                  src={imgUrl}
                  alt={`${productName} - Image ${idx + 1}`}
                  fill
                  sizes="(max-width: 768px) 25vw, 15vw"
                  className="object-cover object-center"
                />
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
