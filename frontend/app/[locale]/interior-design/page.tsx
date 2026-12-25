import type { Metadata } from "next";
import Image from "next/image";
import { ArrowRight, MessageCircle } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { pageLinks } from "@/lib/metadata";
import { WHATSAPP_URL, ZALO_URL } from "@/lib/constants";

const images = ["kitchen.jpg", "bedroom.jpg", "dining.jpg", "kitchen-dark.jpg", "bedroom-wide.jpg", "kitchen-light.jpg", "open-space.jpg", "bedroom-detail.jpg"];

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "interior_design" });
  return { title: t("meta_title"), description: t("meta_description"), alternates: pageLinks(locale, "/interior-design") };
}

export default async function InteriorDesignPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "interior_design" });

  return (
    <div>
      <section className="relative flex min-h-[560px] items-end overflow-hidden bg-neutral-900">
        <Image src="/designer/dining.jpg" alt={t("gallery_alt", { number: 1 })} fill priority sizes="100vw" className="object-cover opacity-65" />
        <div className="absolute inset-0 bg-gradient-to-t from-neutral-950 via-neutral-950/45 to-transparent" />
        <div className="relative mx-auto w-full max-w-7xl px-4 pb-16 sm:px-6 lg:px-8">
          <span className="text-xs font-bold uppercase tracking-[0.2em] text-brand-300">{t("badge")}</span>
          <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight text-white sm:text-6xl">{t("title")}</h1>
          <p className="mt-5 max-w-2xl text-base leading-7 text-neutral-200 sm:text-lg">{t("intro")}</p>
          <a href="#contact-design" className="mt-8 inline-flex items-center gap-2 rounded-xl bg-brand-500 px-6 py-3.5 text-sm font-semibold text-white transition-colors hover:bg-brand-600">
            {t("consult")}<ArrowRight className="h-4 w-4" />
          </a>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <span className="text-xs font-bold uppercase tracking-widest text-brand-600">{t("portfolio_badge")}</span>
        <div className="mt-3 grid gap-4 lg:grid-cols-2 lg:items-end">
          <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">{t("portfolio_title")}</h2>
          <p className="text-sm leading-6 text-neutral-600 lg:text-right">{t("portfolio_description")}</p>
        </div>
        <div className="mt-10 grid gap-4 sm:grid-cols-2">
          {images.map((src, index) => (
            <div key={src} className={`relative overflow-hidden rounded-2xl bg-neutral-200 ${index === 0 || index === 5 ? "sm:col-span-2 aspect-[16/7]" : "aspect-video"}`}>
              <Image src={`/designer/${src}`} alt={t("gallery_alt", { number: index + 1 })} fill sizes="(max-width: 640px) 100vw, 50vw" className="object-cover transition-transform duration-500 hover:scale-[1.02]" />
            </div>
          ))}
        </div>
      </section>

      <section className="bg-white py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <span className="text-xs font-bold uppercase tracking-widest text-brand-600">{t("process_badge")}</span>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">{t("process_title")}</h2>
          <div className="mt-10 grid gap-5 md:grid-cols-3">
            {[1, 2, 3].map((step) => (
              <div key={step} className="rounded-2xl border border-neutral-200 p-6">
                <span className="text-4xl font-light text-brand-400">0{step}</span>
                <h3 className="mt-5 text-lg font-semibold">{t(`step_${step}_title`)}</h3>
                <p className="mt-2 text-sm leading-6 text-neutral-600">{t(`step_${step}_description`)}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="contact-design" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="rounded-3xl bg-neutral-900 px-6 py-12 text-center text-white sm:px-10">
          <h2 className="text-3xl font-semibold">{t("cta_title")}</h2>
          <p className="mx-auto mt-3 max-w-2xl text-sm leading-6 text-neutral-300">{t("cta_description")}</p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <a href={WHATSAPP_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-6 py-3 text-sm font-semibold hover:bg-brand-600"><MessageCircle className="h-4 w-4" />{t("call")}</a>
            <a href={ZALO_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-xl border border-white/20 px-6 py-3 text-sm font-medium text-neutral-300 hover:bg-white/10"><MessageCircle className="h-4 w-4" />{t("zalo")}</a>
          </div>
        </div>
      </section>
    </div>
  );
}
