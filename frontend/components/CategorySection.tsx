"use client";

import Link from "next/link";
import Image from "next/image";
import { ArrowUpRight } from "lucide-react";
import { useTranslations, useLocale } from "next-intl";

const MAIN_CATEGORIES = [
  {
    slug: "sofa",
    image: "https://images.unsplash.com/photo-1493663284031-b7e3aefcae8e?auto=format&fit=crop&w=800&q=80",
  },
  {
    slug: "giuong",
    image: "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=800&q=80",
  },
  {
    slug: "tu",
    image: "https://images.unsplash.com/photo-1595428774223-ef52624120d2?auto=format&fit=crop&w=800&q=80",
  },
  {
    slug: "ban",
    image: "https://images.unsplash.com/photo-1530018607912-eff2daa1bac4?auto=format&fit=crop&w=800&q=80",
  },
  {
    slug: "ghe",
    image: "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=800&q=80",
  },
];

export default function CategorySection() {
  const tCatSection = useTranslations("category_section");
  const tCat = useTranslations("categories");
  const locale = useLocale();

  return (
    <section className="py-16 bg-neutral-100/60 border-t border-neutral-200/60">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
        <div className="text-center max-w-xl mx-auto space-y-2">
          <span className="text-xs font-bold uppercase tracking-widest text-brand-600">
            {tCatSection("badge")}
          </span>
          <h2 className="text-3xl sm:text-4xl font-light tracking-tight text-neutral-900">
            {tCatSection("title_prefix")}{" "}
            <span className="font-semibold">{tCatSection("title_highlight")}</span>
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-6">
          {MAIN_CATEGORIES.map((cat) => {
            const title = tCat.has(cat.slug) ? tCat(cat.slug) : cat.slug;
            const desc = tCat.has(`${cat.slug}_desc`) ? tCat(`${cat.slug}_desc`) : "";
            return (
              <Link
                key={cat.slug}
                href={`/${locale}/products?category=${encodeURIComponent(cat.slug)}`}
                className="group bg-white rounded-2xl p-4 border border-neutral-200/80 shadow-sm hover:shadow-lg transition-all duration-300 flex flex-col space-y-4"
              >
                <div className="relative w-full aspect-square rounded-xl overflow-hidden bg-neutral-100">
                  <Image
                    src={cat.image}
                    alt={title}
                    fill
                    sizes="(max-width: 768px) 100vw, 20vw"
                    className="object-cover object-center group-hover:scale-105 transition-transform duration-500"
                  />
                </div>

                <div className="flex items-center justify-between pt-1">
                  <div>
                    <h3 className="font-semibold text-neutral-900 text-base group-hover:text-brand-600 transition-colors">
                      {title}
                    </h3>
                    {desc && (
                      <p className="text-xs text-neutral-400 font-light line-clamp-1">
                        {desc}
                      </p>
                    )}
                  </div>
                  <div className="w-8 h-8 rounded-full bg-neutral-100 text-neutral-600 group-hover:bg-brand-600 group-hover:text-white flex items-center justify-center transition-colors">
                    <ArrowUpRight className="w-4 h-4" />
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    </section>
  );
}
