import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "../globals.css";
import Navbar from "@/components/Navbar";
import { headers } from "next/headers";
import { notFound } from "next/navigation";
import { NextIntlClientProvider } from "next-intl";
import { getMessages, getTranslations } from "next-intl/server";
import Link from "next/link";
import Image from "next/image";
import { CONTACT_EMAIL, PHONE_DISPLAY, TELEGRAM_URL, WHATSAPP_URL, ZALO_URL } from "@/lib/constants";
import { requestOrigin } from "@/lib/contact-links.mjs";
import { isLocale } from "@/i18n/request";

const inter = Inter({
  subsets: ["latin", "vietnamese"],
  variable: "--font-inter",
});

export async function generateMetadata({
  params
}: {
  params: Promise<{ locale: string }>
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "meta" });
  return {
    metadataBase: new URL(requestOrigin(await headers())),
    title: t("title"),
    description: t("description"),
    icons: { icon: "/icon.png", apple: "/apple-icon.png" },
    openGraph: { siteName: "GOLDEN OCEAN", images: ["/designer/dining.jpg"] },
  };
}

export default async function LocaleLayout({
  children,
  params
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  // Files that do not exist (/foo.txt) skip the language redirect and arrive here as a "locale".
  if (!isLocale(locale)) notFound();
  const messages = await getMessages({ locale });
  const tFooter = await getTranslations({ locale, namespace: "footer" });

  return (
    <html lang={locale} className={inter.variable}>
      <body className="min-h-screen flex flex-col bg-neutral-50 text-neutral-900 font-sans">
        <NextIntlClientProvider locale={locale} messages={messages}>
          <Navbar />

          <main className="flex-1">{children}</main>

          <footer className="relative overflow-hidden bg-neutral-900 text-neutral-400 text-xs border-t border-neutral-800 py-10 mt-16">
            <Image src="/Golden_Ocean.png" alt="" width={260} height={260} className="pointer-events-none absolute -right-10 -top-20 opacity-[0.07]" />
            <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid gap-6 text-center sm:grid-cols-3 sm:text-left">
              <div>
                <p className="font-semibold text-white text-sm">{tFooter("title")}</p>
                <p className="mt-1 font-light text-neutral-500">
                  {tFooter("description")}
                </p>
              </div>
              <div className="space-y-1">
                <Link href={`/${locale}/about`} className="block font-semibold text-white hover:text-brand-300">
                  {tFooter("about")}
                </Link>
                <a href={WHATSAPP_URL} target="_blank" rel="noreferrer" className="block font-semibold text-brand-300 hover:text-white">WhatsApp: {PHONE_DISPLAY}</a>
                <a href={ZALO_URL} target="_blank" rel="noreferrer" className="block text-neutral-500 hover:text-white">Zalo: {PHONE_DISPLAY}</a>
                <a href={TELEGRAM_URL} target="_blank" rel="noreferrer" className="block text-neutral-500 hover:text-white">Telegram: {PHONE_DISPLAY}</a>
                <a href={`mailto:${CONTACT_EMAIL}`} className="block text-neutral-500 hover:text-white">{CONTACT_EMAIL}</a>
              </div>
              <p className="font-light sm:text-right">
                {tFooter("copyright", { year: new Date().getFullYear() })}
              </p>
            </div>
          </footer>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
