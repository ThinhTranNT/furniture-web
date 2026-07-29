"use client";

import { Flame, Sparkles, Clock, LayoutGrid } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";

export type TabType = "all" | "featured" | "best_seller" | "newest";

interface ProductTabsProps {
  activeTab: TabType;
  onTabChange: (tab: TabType) => void;
}

export default function ProductTabs({ activeTab, onTabChange }: ProductTabsProps) {
  const { t } = useLanguage();

  const tabs = [
    { id: "all", label: t("product.all"), icon: LayoutGrid },
    { id: "featured", label: t("product.featured"), icon: Sparkles },
    { id: "best_seller", label: t("product.best_seller"), icon: Flame },
    { id: "newest", label: t("product.newest"), icon: Clock },
  ] as const;

  return (
    <div className="flex items-center gap-1.5 p-1.5 bg-neutral-100/80 rounded-2xl border border-neutral-200/60 w-fit max-w-full overflow-x-auto">
      {tabs.map((tab) => {
        const Icon = tab.icon;
        const isActive = activeTab === tab.id;

        return (
          <button
            key={tab.id}
            onClick={() => onTabChange(tab.id as TabType)}
            className={`inline-flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-xl transition-all whitespace-nowrap ${
              isActive
                ? "bg-white text-neutral-900 shadow-sm font-semibold"
                : "text-neutral-600 hover:text-neutral-900 hover:bg-white/50"
            }`}
          >
            <Icon className={`w-4 h-4 ${isActive ? "text-brand-600" : "text-neutral-400"}`} />
            <span>{tab.label}</span>
          </button>
        );
      })}
    </div>
  );
}
