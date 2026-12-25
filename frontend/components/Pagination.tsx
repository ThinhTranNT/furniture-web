"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";
import { useTranslations } from "next-intl";

interface PaginationProps {
  currentPage: number;
  totalPages: number;
  totalItems: number;
  onPageChange: (page: number) => void;
}

export default function Pagination({
  currentPage,
  totalPages,
  totalItems,
  onPageChange,
}: PaginationProps) {
  const t = useTranslations("pagination");

  if (totalPages <= 1) return null;

  return (
    <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-8 border-t border-neutral-200/80">
      {/* Total Items Info */}
      <div className="text-sm text-neutral-500 font-light">
        {t("info", {
          current: currentPage,
          total: totalPages,
          items: totalItems,
        })}
      </div>

      {/* Pagination Controls */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => onPageChange(currentPage - 1)}
          disabled={currentPage <= 1}
          className="inline-flex items-center justify-center gap-1.5 px-4 py-2 text-sm font-medium rounded-xl border border-neutral-300 bg-white text-neutral-700 hover:bg-neutral-50 disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:bg-white transition-colors"
          aria-label={t("previous")}
        >
          <ChevronLeft className="w-4 h-4" />
          <span className="hidden sm:inline">{t("previous")}</span>
        </button>

        {/* Page numbers indicator pills */}
        <div className="flex items-center gap-1 px-2">
          {Array.from({ length: totalPages }).map((_, idx) => {
            const pageNum = idx + 1;
            const isCurrent = pageNum === currentPage;

            // Only display first, last, current, and adjacent pages for clean UX if many pages
            if (
              totalPages > 7 &&
              pageNum !== 1 &&
              pageNum !== totalPages &&
              Math.abs(pageNum - currentPage) > 1
            ) {
              if (pageNum === 2 && currentPage > 3) {
                return (
                  <span key={pageNum} className="text-neutral-400 text-xs px-1">
                    ...
                  </span>
                );
              }
              if (pageNum === totalPages - 1 && currentPage < totalPages - 2) {
                return (
                  <span key={pageNum} className="text-neutral-400 text-xs px-1">
                    ...
                  </span>
                );
              }
              return null;
            }

            return (
              <button
                key={pageNum}
                onClick={() => onPageChange(pageNum)}
                className={`w-9 h-9 text-xs font-semibold rounded-xl transition-all ${
                  isCurrent
                    ? "bg-neutral-900 text-white shadow-sm"
                    : "text-neutral-600 hover:bg-neutral-100"
                }`}
              >
                {pageNum}
              </button>
            );
          })}
        </div>

        <button
          onClick={() => onPageChange(currentPage + 1)}
          disabled={currentPage >= totalPages}
          className="inline-flex items-center justify-center gap-1.5 px-4 py-2 text-sm font-medium rounded-xl border border-neutral-300 bg-white text-neutral-700 hover:bg-neutral-50 disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:bg-white transition-colors"
          aria-label={t("next")}
        >
          <span className="hidden sm:inline">{t("next")}</span>
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
