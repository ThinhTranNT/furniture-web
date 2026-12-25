'use client';

import { NOTHING, selectedCount, Selection } from '@/lib/bulk-selection.mjs';

/** Shows what is ticked, offers everything that matches the filter, and holds the action buttons. */
export default function SelectionBar({ selection, total, onChange, children }: {
  selection: Selection;
  total: number;
  onChange: (selection: Selection) => void;
  children: React.ReactNode;
}) {
  const count = selectedCount(selection, total);
  if (!count) return null;
  return (
    <section aria-label="Sản phẩm đã chọn" className="mb-3 grid gap-3 rounded-2xl border border-neutral-900 bg-white p-4 text-sm shadow-sm">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <p role="status" className="font-semibold">{selection.all ? `Đã chọn tất cả ${count.toLocaleString('vi-VN')} sản phẩm khớp bộ lọc` : `Đã chọn ${count.toLocaleString('vi-VN')} sản phẩm`}</p>
        {!selection.all && total > count && <button type="button" className="underline underline-offset-2" onClick={() => onChange({ all: true, ids: [] })}>Chọn tất cả {total.toLocaleString('vi-VN')} sản phẩm khớp bộ lọc</button>}
        <button type="button" className="underline underline-offset-2" onClick={() => onChange(NOTHING)}>Bỏ chọn</button>
      </div>
      <div className="flex flex-wrap gap-2">{children}</div>
    </section>
  );
}

export const bulkButton = 'inline-flex items-center gap-1.5 rounded-lg border bg-white px-3 py-2 text-xs font-medium hover:bg-neutral-50 disabled:opacity-50';
export const dangerButton = 'inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50 disabled:opacity-50';
