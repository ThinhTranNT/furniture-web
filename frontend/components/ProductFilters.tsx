"use client";

import { useState, useEffect } from "react";
import { Search, Filter, RotateCcw, ArrowUpDown } from "lucide-react";
import { CATEGORIES, ROOMS, SUB_CATEGORIES, SORT_OPTIONS } from "@/lib/constants";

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

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onFilterChange({
      search,
      category,
      room,
      sub_category: subCategory,
      sort,
    });
  };

  const handleCategoryChange = (val: string) => {
    setCategory(val);
    onFilterChange({ search, category: val, room, sub_category: subCategory, sort });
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
    <div className="bg-white rounded-2xl border border-neutral-200/80 p-5 shadow-sm space-y-4">
      {/* Search Input Bar */}
      <form onSubmit={handleSearchSubmit} className="relative w-full">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Tìm kiếm tên sản phẩm..."
          className="w-full pl-11 pr-24 py-3 bg-neutral-50 hover:bg-neutral-100/80 focus:bg-white border border-neutral-200 focus:border-neutral-900 rounded-xl text-sm font-medium text-neutral-900 placeholder:text-neutral-400 outline-none transition-all"
        />
        <Search className="w-5 h-5 text-neutral-400 absolute left-3.5 top-1/2 -translate-y-1/2" />

        <button
          type="submit"
          className="absolute right-2 top-1/2 -translate-y-1/2 px-4 py-1.5 bg-neutral-900 hover:bg-neutral-800 text-white text-xs font-semibold rounded-lg transition-colors"
        >
          Tìm kiếm
        </button>
      </form>

      {/* Select Filter Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-1">
        {/* Category Select */}
        <div className="relative">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-neutral-400 mb-1">
            Danh mục
          </label>
          <select
            value={category}
            onChange={(e) => handleCategoryChange(e.target.value)}
            className="w-full py-2.5 px-3 bg-neutral-50 border border-neutral-200 focus:border-neutral-900 rounded-xl text-xs font-medium text-neutral-800 outline-none transition-all cursor-pointer"
          >
            <option value="">Tất cả danh mục</option>
            {CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>

        {/* Room Select */}
        <div className="relative">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-neutral-400 mb-1">
            Không gian
          </label>
          <select
            value={room}
            onChange={(e) => handleRoomChange(e.target.value)}
            className="w-full py-2.5 px-3 bg-neutral-50 border border-neutral-200 focus:border-neutral-900 rounded-xl text-xs font-medium text-neutral-800 outline-none transition-all cursor-pointer"
          >
            <option value="">Tất cả phòng</option>
            {ROOMS.map((r) => (
              <option key={r.slug} value={r.slug}>
                {r.label}
              </option>
            ))}
          </select>
        </div>

        {/* Sub-Category Select */}
        <div className="relative">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-neutral-400 mb-1">
            Phân loại phụ
          </label>
          <select
            value={subCategory}
            onChange={(e) => handleSubCategoryChange(e.target.value)}
            className="w-full py-2.5 px-3 bg-neutral-50 border border-neutral-200 focus:border-neutral-900 rounded-xl text-xs font-medium text-neutral-800 outline-none transition-all cursor-pointer"
          >
            <option value="">Tất cả phân loại</option>
            {SUB_CATEGORIES.map((sub) => (
              <option key={sub.slug} value={sub.slug}>
                {sub.label}
              </option>
            ))}
          </select>
        </div>

        {/* Sort Select */}
        <div className="relative">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-neutral-400 mb-1">
            Sắp xếp
          </label>
          <select
            value={sort}
            onChange={(e) => handleSortChange(e.target.value)}
            className="w-full py-2.5 px-3 bg-neutral-50 border border-neutral-200 focus:border-neutral-900 rounded-xl text-xs font-medium text-neutral-800 outline-none transition-all cursor-pointer"
          >
            <option value="">Mặc định</option>
            {SORT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Filter Action Bar */}
      {hasActiveFilters && (
        <div className="pt-2 flex justify-end border-t border-neutral-100">
          <button
            type="button"
            onClick={onResetFilters}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-neutral-500 hover:text-neutral-900 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Xóa tất cả bộ lọc</span>
          </button>
        </div>
      )}
    </div>
  );
}
