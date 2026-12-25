"use client";

import { useState, useEffect } from "react";
import { RotateCcw } from "lucide-react";
import { CATEGORIES, ROOMS, SUB_CATEGORIES } from "@/lib/constants";
import { useTranslations } from "next-intl";

interface ProductFiltersProps {
  initialSearch?: string;
  initialCategory?: string;
  initialRoom?: string;
  initialSubCategory?: string;
  initialSort?: string;
  onFilterChange: (filters: {
    search?: string;
    category?: string;
    room?: string;
    sub_category?: string;
    sort?: string;
  }) => void;
  onResetFilters: () => void;
}

export default function ProductFilters({
  initialSearch = "",
  initialCategory = "",
  initialRoom = "",
  initialSubCategory = "",
  initialSort = "",
  onFilterChange,
  onResetFilters,
}: ProductFiltersProps) {
  const t = useTranslations("filters");
  const tCat = useTranslations("categories");
  const tRooms = useTranslations("rooms");
  const tSub = useTranslations("sub_categories");

  const [search, setSearch] = useState(initialSearch);
  const [category, setCategory] = useState(initialCategory);
  const [room, setRoom] = useState(initialRoom);
  const [subCategory, setSubCategory] = useState(initialSubCategory);
  const [sort, setSort] = useState(initialSort);

  // Sync state with props if parent changes initial props
  useEffect(() => {
    setSearch(initialSearch);
    setCategory(initialCategory);
    setRoom(initialRoom);
    setSubCategory(initialSubCategory);
    setSort(initialSort);
  }, [initialSearch, initialCategory, initialRoom, initialSubCategory, initialSort]);

  const handleCategoryChange = (val: string) => {
    const nextSubCategory = !val || SUB_CATEGORIES.some((sub) => sub.slug === subCategory && sub.category === val)
      ? subCategory
      : "";
    setCategory(val);
    setSubCategory(nextSubCategory);
    onFilterChange({ search, category: val, room, sub_category: nextSubCategory, sort });
  };

  const handleRoomChange = (val: string) => {
    setRoom(val);
    onFilterChange({ search, category, room: val, sub_category: subCategory, sort });
  };

  const handleSubCategoryChange = (val: string) => {
    setSubCategory(val);
    onFilterChange({ search, category, room, sub_category: val, sort });
  };

  const handleSortChange = (val: string) => {
    setSort(val);
    onFilterChange({ search, category, room, sub_category: subCategory, sort: val });
  };

  const hasActiveFilters = Boolean(search || category || room || subCategory || sort);

  return (
    <div className="bg-white rounded-2xl border border-neutral-200/80 p-4 shadow-sm space-y-3">
      {/* Reset Filter Button Row (if any filter is active) */}
      {hasActiveFilters && (
        <div className="flex items-center justify-between pb-2 border-b border-neutral-100">
          <span className="text-xs text-neutral-500 font-medium">{t("active_filters")}</span>
          <button
            type="button"
            onClick={onResetFilters}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-neutral-500 hover:text-neutral-900 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>{t("reset_filters")}</span>
          </button>
        </div>
      )}

      {/* Select Filter Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        {/* Category Select */}
        <div className="relative">
          <label htmlFor="filter-category" className="block text-[10px] font-semibold uppercase tracking-wider text-neutral-400 mb-0.5">
            {t("category")}
          </label>
          <select
            id="filter-category"
            value={category}
            onChange={(e) => handleCategoryChange(e.target.value)}
            className="w-full py-2 px-2.5 bg-neutral-50 border border-neutral-200 focus:border-neutral-900 rounded-lg text-xs font-medium text-neutral-800 outline-none transition-all cursor-pointer"
          >
            <option value="">{t("all_categories")}</option>
            {CATEGORIES.map((cat) => (
              <option key={cat.slug} value={cat.slug}>
                {tCat.has(cat.slug) ? tCat(cat.slug) : cat.label}
              </option>
            ))}
          </select>
        </div>

        {/* Room Select */}
        <div className="relative">
          <label htmlFor="filter-room" className="block text-[10px] font-semibold uppercase tracking-wider text-neutral-400 mb-0.5">
            {t("room")}
          </label>
          <select
            id="filter-room"
            value={room}
            onChange={(e) => handleRoomChange(e.target.value)}
            className="w-full py-2 px-2.5 bg-neutral-50 border border-neutral-200 focus:border-neutral-900 rounded-lg text-xs font-medium text-neutral-800 outline-none transition-all cursor-pointer"
          >
            <option value="">{t("all_rooms")}</option>
            {ROOMS.map((r) => (
              <option key={r.slug} value={r.slug}>
                {tRooms.has(r.slug) ? tRooms(r.slug) : r.label}
              </option>
            ))}
          </select>
        </div>

        {/* Sub-Category Select */}
        <div className="relative">
          <label htmlFor="filter-sub_category" className="block text-[10px] font-semibold uppercase tracking-wider text-neutral-400 mb-0.5">
            {t("sub_category")}
          </label>
          <select
            id="filter-sub_category"
            value={subCategory}
            onChange={(e) => handleSubCategoryChange(e.target.value)}
            className="w-full py-2 px-2.5 bg-neutral-50 border border-neutral-200 focus:border-neutral-900 rounded-lg text-xs font-medium text-neutral-800 outline-none transition-all cursor-pointer"
          >
            <option value="">{t("all_sub_categories")}</option>
            {SUB_CATEGORIES.filter((sub) => !category || sub.category === category).map((sub) => (
              <option key={sub.slug} value={sub.slug}>
                {tSub.has(sub.slug) ? tSub(sub.slug) : sub.label}
              </option>
            ))}
          </select>
        </div>

        {/* Sort Select */}
        <div className="relative">
          <label htmlFor="filter-sort" className="block text-[10px] font-semibold uppercase tracking-wider text-neutral-400 mb-0.5">
            {t("sort")}
          </label>
          <select
            id="filter-sort"
            value={sort}
            onChange={(e) => handleSortChange(e.target.value)}
            className="w-full py-2 px-2.5 bg-neutral-50 border border-neutral-200 focus:border-neutral-900 rounded-lg text-xs font-medium text-neutral-800 outline-none transition-all cursor-pointer"
          >
            <option value="">{t("sort_default")}</option>
            <option value="price_asc">{t("sort_price_asc")}</option>
            <option value="price_desc">{t("sort_price_desc")}</option>
            <option value="newest">{t("sort_newest")}</option>
          </select>
        </div>
      </div>
    </div>
  );
}
