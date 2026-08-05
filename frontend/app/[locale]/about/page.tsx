import type { Metadata } from "next";
import { Clock3, Mail, MapPin, Phone, Sparkles } from "lucide-react";
import { getTranslations } from "next-intl/server";

export async function generateMetadata({ params: { locale } }: { params: { locale: string } }): Promise<Metadata> {
  const t = await getTranslations({ locale, namespace: "about" });
  return { title: `${t("title")} | LUXE HOME`, description: t("intro") };
}

export default async function AboutPage({ params: { locale } }: { params: { locale: string } }) {
  const t = await getTranslations({ locale, namespace: "about" });

  const contacts = [
    { icon: Phone, label: t("phone"), value: "0901 234 567", href: "tel:+84901234567" },
    { icon: Mail, label: t("email"), value: "hello@luxehome.vn", href: "mailto:hello@luxehome.vn" },
    { icon: MapPin, label: t("address_label"), value: t("address"), href: "https://maps.google.com/?q=Ho+Chi+Minh+City" },
    { icon: Clock3, label: t("hours_label"), value: t("hours") },
  ];

  return (
    <div>
      <section className="bg-neutral-900 py-20 text-white">
        <div className="max-w-4xl mx-auto px-4 text-center">
          <Sparkles className="w-7 h-7 mx-auto mb-5 text-brand-300" />
          <p className="text-xs font-bold uppercase tracking-[0.25em] text-brand-300">LUXE HOME</p>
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
            {contacts.map(({ icon: Icon, label, value, href }) => {
              const content = (
                <div className="flex gap-4 rounded-2xl border border-neutral-200 p-5 transition-colors hover:border-brand-300">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                    <Icon className="h-5 w-5" />
                  </span>
                  <span>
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
