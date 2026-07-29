import Link from "next/link";
import { getTranslations, getLocale } from "next-intl/server";

export default async function NotFound() {
  const locale = await getLocale();
  const t = await getTranslations("not_found");

  return (
    <div className="max-w-7xl mx-auto px-4 py-28 text-center space-y-6">
      <div className="space-y-2">
        <h2 className="text-4xl font-light text-neutral-900">{t("title")}</h2>
        <p className="text-sm text-neutral-500 font-light max-w-md mx-auto">
          {t("subtitle")}
        </p>
      </div>
      <div>
        <Link
          href={`/${locale}`}
          className="inline-block px-6 py-3 bg-neutral-900 text-white text-xs font-semibold rounded-xl hover:bg-neutral-800 transition-colors"
        >
          {t("back_home")}
        </Link>
      </div>
    </div>
  );
}
