import type { Metadata } from "next";
import Image from "next/image";
import { Clock3, Mail, MapPin, MessageCircle } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { pageLinks } from "@/lib/metadata";
import { CONTACT_EMAIL, PHONE_DISPLAY, TELEGRAM_URL, WHATSAPP_URL, ZALO_URL } from "@/lib/constants";

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "about" });
  return { title: `${t("title")} | GOLDEN OCEAN`, description: t("intro"), alternates: pageLinks(locale, "/about") };
}

export default async function AboutPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "about" });

  const contacts = [
    { icon: MessageCircle, label: t("whatsapp"), value: PHONE_DISPLAY, href: WHATSAPP_URL, primary: true },
    { icon: MessageCircle, label: t("zalo"), value: PHONE_DISPLAY, href: ZALO_URL },
    { icon: MessageCircle, label: t("telegram"), value: PHONE_DISPLAY, href: TELEGRAM_URL },
    { icon: Mail, label: t("email"), value: CONTACT_EMAIL, href: `mailto:${CONTACT_EMAIL}` },
    { icon: MapPin, label: t("address_label"), value: t("address"), href: "https://maps.google.com/?q=Ho+Chi+Minh+City" },
    { icon: Clock3, label: t("hours_label"), value: t("hours") },
  ];

  return (
    <div>
      <section className="relative overflow-hidden bg-neutral-900 py-20 text-white">
        <Image src="/Golden_Ocean.png" alt="" width={420} height={420} className="pointer-events-none absolute right-0 top-1/2 -translate-y-1/2 opacity-10" />
        <div className="relative z-10 max-w-4xl mx-auto px-4 text-center">
          <p className="text-xs font-bold uppercase tracking-[0.25em] text-brand-300">GOLDEN OCEAN</p>
          <h1 className="mt-3 text-4xl sm:text-5xl font-semibold">{t("title")}</h1>
          <p className="mt-6 text-lg leading-8 text-neutral-300">{t("intro")}</p>
        </div>
      </section>

      <section className="max-w-5xl mx-auto px-4 sm:px-6 py-16 grid gap-10 md:grid-cols-2 md:items-center">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-brand-600">{t("story_badge")}</p>
          <h2 className="mt-3 text-3xl font-semibold">{t("story_title")}</h2>
        </div>
        <p className="text-neutral-600 leading-8">{t("story")}</p>
      </section>

      <section id="contact" className="scroll-mt-24 bg-white border-y border-neutral-200 py-16">
        <div className="max-w-5xl mx-auto px-4 sm:px-6">
          <div className="text-center max-w-2xl mx-auto">
            <h2 className="text-3xl font-semibold">{t("contact_title")}</h2>
            <p className="mt-3 text-neutral-600">{t("contact_intro")}</p>
          </div>
          <div className="mt-10 grid gap-4 sm:grid-cols-2">
            {contacts.map(({ icon: Icon, label, value, href, primary }) => {
              const content = (
                <div className={`flex gap-4 rounded-2xl border p-5 transition-colors ${primary ? "border-brand-300 bg-brand-50/50" : "border-neutral-200 hover:border-brand-300"}`}>
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                    <Icon className="h-5 w-5" />
                  </span>
                  <span className="min-w-0 [overflow-wrap:anywhere]">
                    <span className="block text-sm text-neutral-500">{label}</span>
                    <span className="mt-1 block font-semibold text-neutral-900">{value}</span>
                  </span>
                </div>
              );
              return href ? <a key={label} href={href} target={href.startsWith("http") ? "_blank" : undefined} rel="noreferrer">{content}</a> : <div key={label}>{content}</div>;
            })}
          </div>
        </div>
      </section>
    </div>
  );
}
