"use client";

import { useTranslations } from "next-intl";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const t = useTranslations("error");

  return (
    <div className="max-w-7xl mx-auto px-4 py-24 text-center space-y-6">
      <div className="space-y-2">
        <h2 className="text-3xl font-light text-neutral-900">{t("title")}</h2>
        <p className="text-sm text-neutral-500 font-light max-w-md mx-auto">
          {error.message || t("subtitle")}
        </p>
      </div>
      <button
        onClick={() => reset()}
        className="px-6 py-2.5 bg-neutral-900 text-white text-xs font-semibold rounded-xl hover:bg-neutral-800 transition-colors"
      >
        {t("retry")}
      </button>
    </div>
  );
}
