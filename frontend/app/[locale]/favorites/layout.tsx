import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { pageLinks } from "@/lib/metadata";

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "favorites" });
  return { title: `${t("title")} | GOLDEN OCEAN`, alternates: pageLinks(locale, "/favorites"), robots: { index: false } };
}

export default function FavoritesLayout({ children }: { children: React.ReactNode }) {
  return children;
}
