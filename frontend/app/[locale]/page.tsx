import type { Metadata } from "next";
import HeroSection from "@/components/HeroSection";
import RoomSection from "@/components/RoomSection";
import CategorySection from "@/components/CategorySection";
import ProductGrid from "@/components/ProductGrid";
import { getProducts } from "@/lib/api";
import { Product } from "@/types/product";
import { ArrowRight, MessageCircle, MessagesSquare, Ruler, ShieldCheck, Sparkles, Truck } from "lucide-react";
import Link from "next/link";
import Image from "next/image";
import { getTranslations } from "next-intl/server";
import { pageLinks } from "@/lib/metadata";
import { WHATSAPP_URL, ZALO_URL } from "@/lib/constants";

export const revalidate = 0;

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }): Promise<Metadata> {
  return { alternates: pageLinks((await params).locale, "") };
}

export default async function HomePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "featured" });
  const tServices = await getTranslations({ locale, namespace: "services" });
  const tConsultation = await getTranslations({ locale, namespace: "consultation" });

  const services = [
    { icon: ShieldCheck, key: "warranty" },
    { icon: Truck, key: "delivery" },
    { icon: MessagesSquare, key: "planning" },
    { icon: Ruler, key: "customization" },
  ] as const;

  let featuredProducts: Product[] = [];
  try {
    const data = await getProducts({ featured: true, limit: 8, locale: locale === "en" || locale === "km" ? locale : "vi" });
    featuredProducts = data.items;
  } catch (error) {
    console.error("Failed to load featured products:", error);
  }

  return (
    <div className="space-y-12">
      {/* Hero Banner Section */}
      <HeroSection />

      {/* Featured Products Section */}
      <section className="py-12 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div className="space-y-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-widest text-brand-600">
              <Sparkles className="w-3.5 h-3.5" />
              {t("badge")}
            </span>
            <h2 className="text-3xl sm:text-4xl font-light tracking-tight text-neutral-900">
              {t("title_prefix")}{" "}
              <span className="font-semibold">{t("title_highlight")}</span>
            </h2>
          </div>

          <Link
            href={`/${locale}/products?featured=true`}
            className="inline-flex items-center gap-2 text-sm font-semibold text-neutral-700 hover:text-brand-600 transition-colors group"
          >
            <span>{t("view_all")}</span>
            <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </Link>
        </div>

        {featuredProducts.length > 0 ? (
          <ProductGrid products={featuredProducts} />
        ) : (
          <div className="text-center py-12 text-neutral-400 font-light">
            {t("updating")}
          </div>
        )}
      </section>

      <section className="border-y border-neutral-200/80 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {services.map(({ icon: Icon, key }) => (
            <div key={key} className="flex items-start gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                <Icon className="h-5 w-5" />
              </span>
              <div>
                <h3 className="text-sm font-semibold text-neutral-900">{tServices(`${key}_title`)}</h3>
                <p className="mt-1 text-xs leading-5 text-neutral-500">{tServices(`${key}_description`)}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Room Spaces Section */}
      <RoomSection />

      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid overflow-hidden rounded-3xl bg-neutral-900 lg:grid-cols-2">
          <div className="relative min-h-80 lg:order-2">
            <Image src="/designer/kitchen.jpg" alt={tConsultation("design_image_alt")} fill sizes="(max-width: 1024px) 100vw, 640px" className="object-cover" />
          </div>
          <div className="flex flex-col justify-center px-6 py-12 text-white sm:px-10">
            <span className="text-xs font-bold uppercase tracking-widest text-brand-300">{tConsultation("design_badge")}</span>
            <h2 className="mt-3 text-3xl font-semibold">{tConsultation("design_title")}</h2>
            <p className="mt-4 text-sm leading-6 text-neutral-300">{tConsultation("design_description")}</p>
            <Link href={`/${locale}/interior-design`} className="mt-7 inline-flex w-fit items-center gap-2 rounded-xl bg-brand-500 px-6 py-3 text-sm font-semibold hover:bg-brand-600 transition-colors">
              {tConsultation("design_cta")}
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>

      {/* Category Section */}
      <CategorySection />

      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="rounded-3xl bg-neutral-900 px-6 py-12 text-center text-white sm:px-10">
          <MessageCircle className="mx-auto h-8 w-8 text-brand-300" />
          <h2 className="mt-4 text-2xl sm:text-3xl font-semibold">{tConsultation("title")}</h2>
          <p className="mx-auto mt-3 max-w-2xl text-sm leading-6 text-neutral-300">{tConsultation("description")}</p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <a href={WHATSAPP_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-6 py-3 text-sm font-semibold hover:bg-brand-600 transition-colors">
              <MessageCircle className="h-4 w-4" />
              {tConsultation("call")}
            </a>
            <a href={ZALO_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-xl border border-white/20 px-6 py-3 text-sm font-medium text-neutral-300 hover:border-white/50 hover:text-white transition-colors">
              <MessageCircle className="h-4 w-4" />
              {tConsultation("zalo")}
            </a>
          </div>
        </div>
      </section>
    </div>
  );
}
