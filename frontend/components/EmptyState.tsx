"use client";

import { SearchX, RotateCcw } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";

interface EmptyStateProps {
  onResetFilters?: () => void;
  message?: string;
}

export default function EmptyState({
  onResetFilters,
  message,
}: EmptyStateProps) {
  const { t } = useLanguage();

  return (
    <div className="bg-white border border-neutral-200 rounded-2xl p-12 text-center max-w-lg mx-auto my-8 shadow-sm space-y-5">
      <div className="w-16 h-16 rounded-full bg-neutral-100 text-neutral-400 flex items-center justify-center mx-auto">
        <SearchX className="w-8 h-8" />
      </div>

      <div className="space-y-2">
        <h3 className="text-lg font-semibold text-neutral-900">{t("empty.title")}</h3>
        <p className="text-sm text-neutral-500 font-light leading-relaxed">
          {message || t("empty.subtitle")}
        </p>
      </div>

      {onResetFilters && (
        <button
          onClick={onResetFilters}
          className="inline-flex items-center gap-2 px-5 py-2.5 bg-neutral-900 hover:bg-neutral-800 text-white text-sm font-medium rounded-xl shadow-sm transition-all"
        >
          <RotateCcw className="w-4 h-4" />
          <span>{t("empty.reset_button")}</span>
        </button>
      )}
    </div>
  );
}
