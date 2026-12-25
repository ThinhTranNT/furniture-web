'use client';

import Image from 'next/image';
import { useState } from 'react';
import { Package, RotateCcw, Search, Trash2, X } from 'lucide-react';
import { isSelected, NOTHING, selectedCount, Selection, selectionRequest, shopTime, toggleOne, togglePage } from '@/lib/bulk-selection.mjs';
import { ProductListResponse } from '@/types/product';
import { loadProducts } from '../actions';
import BulkDialog, { BulkJob } from '../BulkDialog';
import SelectionBar, { bulkButton, dangerButton } from '../SelectionBar';

export default function TrashAdmin({ initial }: { initial: ProductListResponse }) {
  const [data, setData] = useState(initial);
  const [search, setSearch] = useState('');
  const [applied, setApplied] = useState('');
  const [selection, setSelection] = useState<Selection>(NOTHING);
  const [job, setJob] = useState<BulkJob | null>(null);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const pageIds = data.items.map((item) => item.id);
  const count = selectedCount(selection, data.total_items);

  async function reload(page = 1, query = applied) {
    setBusy(true);
    try {
      let result = await loadProducts({ limit: 20, page, search: query, status: 'trash' });
      // Restoring or erasing the last page leaves it empty.
      if (result.ok && !result.data.items.length && page > 1) result = await loadProducts({ limit: 20, page: result.data.total_pages, search: query, status: 'trash' });
      if (!result.ok) throw new Error(result.error);
      setData(result.data);
      if (query !== applied) setSelection(NOTHING);
      setApplied(query);
    } catch {
      setMessage('Không thể tải Thùng rác.');
    } finally {
      setBusy(false);
    }
  }

  const start = (action: 'restore' | 'erase', id?: number) => setJob(id === undefined
    ? { action, target: selectionRequest(selection, { search: applied }), expected: count }
    : { action, target: { ids: [id] }, expected: 1 });

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-6">
        <p className="text-sm font-semibold text-brand-600">Quản trị catalog</p>
        <h1 className="text-3xl font-bold tracking-tight">Thùng rác</h1>
        <p className="mt-1 text-sm text-neutral-500">{data.total_items.toLocaleString('vi-VN')} sản phẩm. Khách không thấy các sản phẩm này. Website không bao giờ tự xóa chúng; SKU và slug vẫn được giữ chỗ.</p>
      </header>

      {message && <div className="mb-5 flex items-center justify-between rounded-xl border bg-white px-4 py-3 text-sm shadow-sm" role="status"><span>{message}</span><button onClick={() => setMessage('')} aria-label="Đóng thông báo"><X className="h-4 w-4" /></button></div>}

      <form className="mb-5 flex gap-2 rounded-2xl border bg-white p-4 shadow-sm" onSubmit={(event) => { event.preventDefault(); reload(1, search); }}>
        <label className="relative min-w-0 flex-1">
          <span className="sr-only">Tìm trong Thùng rác</span>
          <Search className="absolute left-3 top-3 h-4 w-4 text-neutral-400" />
          <input className="w-full rounded-xl border py-2.5 pl-9 pr-3 text-sm outline-none focus:border-neutral-700" placeholder="Tên, mô tả hoặc SKU" maxLength={100} value={search} onChange={(event) => setSearch(event.target.value)} />
        </label>
        <button className="rounded-xl bg-neutral-900 px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50" disabled={busy}>Tìm</button>
      </form>

      <SelectionBar selection={selection} total={data.total_items} onChange={setSelection}>
        <button type="button" className={bulkButton} disabled={busy} onClick={() => start('restore')}><RotateCcw className="h-3.5 w-3.5" aria-hidden /> Khôi phục</button>
        <button type="button" className={dangerButton} disabled={busy} onClick={() => start('erase')}><Trash2 className="h-3.5 w-3.5" aria-hidden /> Xóa vĩnh viễn</button>
      </SelectionBar>

      <div className="overflow-hidden rounded-2xl border bg-white shadow-sm">
        {data.items.length > 0 && (
          <label className="flex items-center gap-3 border-b bg-neutral-50 px-4 py-3 text-sm"><input type="checkbox" className="h-4 w-4" checked={pageIds.every((id) => isSelected(selection, id))} onChange={() => setSelection(togglePage(selection, pageIds))} /> Chọn cả trang</label>
        )}
        <ul className="divide-y">
          {data.items.map((product) => (
            <li key={product.id} className="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
              <input type="checkbox" className="h-4 w-4 shrink-0" aria-label={`Chọn ${product.name}`} checked={isSelected(selection, product.id)} onChange={() => setSelection(toggleOne(selection, product.id, pageIds))} />
              <div className="relative h-14 w-14 shrink-0 overflow-hidden rounded-xl bg-neutral-100">
                {product.primary_image_url ? <Image src={product.primary_image_url} alt="" fill sizes="56px" className="object-cover" /> : <Package className="m-4 h-6 w-6 text-neutral-400" />}
              </div>
              <div className="min-w-0 flex-1 basis-40">
                <p className="font-semibold text-neutral-900 [overflow-wrap:anywhere]">{product.name}</p>
                <p className="mt-0.5 text-xs text-neutral-500">#{product.id} · {product.sku || 'Chưa có SKU'}{product.is_hidden && ' · Đang ẩn'}</p>
                <p className="mt-0.5 text-xs text-neutral-500">Xóa lúc {product.trashed_at && shopTime(product.trashed_at)} (giờ Campuchia)</p>
              </div>
              <div className="ml-auto flex gap-2">
                <button type="button" className={bulkButton} disabled={busy} onClick={() => start('restore', product.id)}><RotateCcw className="h-3.5 w-3.5" aria-hidden /> Khôi phục</button>
                <button type="button" className={dangerButton} disabled={busy} onClick={() => start('erase', product.id)}><Trash2 className="h-3.5 w-3.5" aria-hidden /> Xóa vĩnh viễn</button>
              </div>
            </li>
          ))}
        </ul>
        {!data.items.length && <div className="grid place-items-center gap-2 px-4 py-16 text-center text-neutral-500"><Trash2 className="h-9 w-9" aria-hidden /><p>{applied ? 'Không tìm thấy sản phẩm phù hợp trong Thùng rác.' : 'Thùng rác trống.'}</p></div>}
      </div>

      <nav className="mt-5 flex items-center justify-between text-sm" aria-label="Phân trang">
        <button className="rounded-xl border bg-white px-4 py-2 disabled:opacity-40" disabled={busy || data.page <= 1} onClick={() => reload(data.page - 1)}>← Trước</button>
        <span className="text-neutral-500">Trang <strong className="text-neutral-900">{data.page}</strong> / {data.total_pages}</span>
        <button className="rounded-xl border bg-white px-4 py-2 disabled:opacity-40" disabled={busy || data.page >= data.total_pages} onClick={() => reload(data.page + 1)}>Sau →</button>
      </nav>

      {job && <BulkDialog job={job} onClose={() => setJob(null)} onApplied={(text) => { setJob(null); setSelection(NOTHING); setMessage(text); window.scrollTo({ top: 0 }); reload(data.page); }} />}
    </div>
  );
}
