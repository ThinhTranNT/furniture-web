import Link from "next/link";
import "./globals.css";
import { getTranslations } from "next-intl/server";
import { defaultLocale } from "@/i18n/routing";

export const metadata = { title: "404 | GOLDEN OCEAN" };

// Addresses outside /vi, /en and /km. Pages inside a language use [locale]/not-found.tsx.
export default async function NotFound() {
  const t = await getTranslations({ locale: defaultLocale, namespace: "not_found" });

  return (
    <html lang={defaultLocale}>
      <body className="grid min-h-screen place-items-center px-4 text-center">
        <main className="space-y-6">
          <h1 className="text-3xl font-light">{t("title")}</h1>
          <p className="text-sm text-neutral-500">{t("subtitle")}</p>
          <Link href={`/${defaultLocale}`} className="inline-block rounded-xl bg-neutral-900 px-6 py-3 text-xs font-semibold text-white">
            {t("back_home")}
          </Link>
        </main>
      </body>
    </html>
  );
}
