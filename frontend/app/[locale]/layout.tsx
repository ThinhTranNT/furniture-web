import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "../globals.css";
import Navbar from "@/components/Navbar";
import { NextIntlClientProvider } from "next-intl";
import { getMessages, getTranslations } from "next-intl/server";

const inter = Inter({
  subsets: ["latin", "vietnamese"],
  variable: "--font-inter",
});

export async function generateMetadata({
  params: { locale }
}: {
  params: { locale: string }
}): Promise<Metadata> {
  const t = await getTranslations({ locale, namespace: "meta" });
  return {
    title: t("title"),
    description: t("description"),
  };
}

export default async function LocaleLayout({
  children,
  params: { locale }
}: {
  children: React.ReactNode;
  params: { locale: string };
}) {
  const messages = await getMessages({ locale });
  const tFooter = await getTranslations({ locale, namespace: "footer" });

  return (
    <html lang={locale} className={inter.variable}>
      <body className="min-h-screen flex flex-col bg-neutral-50 text-neutral-900 font-sans">
        <NextIntlClientProvider locale={locale} messages={messages}>
          <Navbar />

          <main className="flex-1">{children}</main>

          <footer className="bg-neutral-900 text-neutral-400 text-xs border-t border-neutral-800 py-10 mt-16">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-center sm:text-left">
              <div>
                <p className="font-semibold text-white text-sm">{tFooter("title")}</p>
                <p className="mt-1 font-light text-neutral-500">
                  {tFooter("description")}
                </p>
              </div>
              <p className="font-light">
                {tFooter("copyright", { year: new Date().getFullYear() })}
              </p>
            </div>
          </footer>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
