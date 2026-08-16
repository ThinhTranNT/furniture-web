"use client";

import Link from "next/link";
import Image from "next/image";
import { ArrowRight, Sparkles } from "lucide-react";
import { useTranslations, useLocale } from "next-intl";

export default function HeroSection() {
  const t = useTranslations("hero");
  const locale = useLocale();

  return (
    <section className="relative w-full h-[520px] md:h-[620px] bg-neutral-900 overflow-hidden">
      {/* Background Image with Subtle Parallax/Zoom effect */}
      <Image
        src="https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=2000&q=80"
        alt="Golden Ocean luxury furniture"
        fill
        priority
        sizes="100vw"
        className="object-cover object-center opacity-70 scale-105 transition-transform duration-1000"
      />

      {/* Dark Gradient Overlay */}
      <div className="absolute inset-0 bg-gradient-to-r from-neutral-950/80 via-neutral-900/60 to-transparent" />

      {/* Hero Content */}
      <div className="relative max-w-7xl mx-auto h-full px-4 sm:px-6 lg:px-8 flex items-center">
        <div className="max-w-2xl text-white space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/10 backdrop-blur-md border border-white/20 text-xs font-medium tracking-wide uppercase text-neutral-200">
            <Sparkles className="w-3.5 h-3.5 text-brand-400" />
            {t("badge")}
          </div>

          <h1 className="text-4xl sm:text-5xl md:text-6xl font-light tracking-tight leading-[1.15]">
            {t("title_part1")} <br />
            <span className="font-semibold text-brand-300">{t("title_part2")}</span>
          </h1>

          <p className="text-base sm:text-lg text-neutral-300 max-w-xl font-light leading-relaxed">
            {t("subtitle")}
          </p>

          <div className="pt-2 flex flex-wrap gap-3">
            <Link
              href={`/${locale}/products`}
              className="inline-flex items-center gap-3 px-8 py-4 bg-brand-500 hover:bg-brand-600 text-white font-medium rounded-xl shadow-lg shadow-brand-950/20 hover:shadow-brand-600/30 transition-all transform hover:-translate-y-0.5 active:translate-y-0"
            >
              <span>{t("cta_explore")}</span>
              <ArrowRight className="w-5 h-5" />
            </Link>
            <Link
              href={`/${locale}/about#contact`}
              className="inline-flex items-center px-8 py-4 border border-white/40 hover:border-white text-white font-medium rounded-xl transition-colors"
            >
              {t("cta_contact")}
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
