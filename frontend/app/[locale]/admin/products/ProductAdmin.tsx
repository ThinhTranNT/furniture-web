'use client';

import Image from 'next/image';
import { useState } from 'react';
import { Eye, EyeOff, FolderInput, Package, Pencil, Percent, Plus, Search, Trash2, Undo2, X } from 'lucide-react';
import { isSelected, NOTHING, selectedCount, Selection, selectionRequest, toggleOne, togglePage } from '@/lib/bulk-selection.mjs';
import { formatUSD } from '@/lib/format';
import { BulkAction, Category, Product, ProductListResponse, Room } from '@/types/product';
import { ActionResult, loadProducts, removeProduct, restoreProducts, saveProduct } from './actions';
import BulkDialog, { BulkJob } from './BulkDialog';
import ExcelTools from './ExcelTools';
import ProductForm from './ProductForm';
import SelectionBar, { bulkButton, dangerButton } from './SelectionBar';

const NO_FILTER = { search: '', category: '', room: '', status: '' };

export default function ProductAdmin({
  initial,
  categories,
  rooms,
}: {
  initial: ProductListResponse;
  categories: Category[];
  rooms: Room[];
}) {
  const [data, setData] = useState(initial);
  const [editing, setEditing] = useState<Product | 'new' | null>(null);
  const [filter, setFilter] = useState(NO_FILTER);
  // The filter behind the list on screen. Typing in the boxes changes nothing until "Lọc",
  // so "select all matching" always means what the owner is looking at.
  const [applied, setApplied] = useState(NO_FILTER);
  const [selection, setSelection] = useState<Selection>(NOTHING);
  const [job, setJob] = useState<BulkJob | null>(null);
  const [message, setMessage] = useState('');
  const [formError, setFormError] = useState<React.ReactNode>('');
  const [busy, setBusy] = useState(false);

  const pageIds = data.items.map((product) => product.id);

  async function reload(page = 1, wanted = applied) {
    try {
      let result = await loadProducts({ limit: 10, page, ...wanted });
      // The last page can be empty after products left the list.
      if (result.ok && !result.data.items.length && page > 1) result = await loadProducts({ limit: 10, page: result.data.total_pages, ...wanted });
      if (!result.ok) throw new Error(result.error);
      setData(result.data);
      if (wanted !== applied) setSelection(NOTHING);
      setApplied(wanted);
    } catch {
      setMessage('Không thể tải danh sách sản phẩm.');
    }
  }

  function openForm(product: Product | 'new') {
    setFormError('');
    setEditing(product);
  }

  /** Runs one server action; a dropped connection or expired login must not leave the page locked. */
  async function run(action: () => Promise<ActionResult>): Promise<ActionResult> {
    setBusy(true);
    try {
      return await action();
    } catch {
      return { ok: false, error: 'Không kết nối được tới máy chủ. Hãy kiểm tra mạng rồi thử lại.' };
    } finally {
      setBusy(false);
    }
  }

  async function save(payload: unknown) {
    const isNew = editing === 'new';
    setFormError('');
    const result = await run(() => saveProduct(payload, isNew ? undefined : (editing as Product).id));
    if (!result.ok) return setFormError(result.inTrash ? offerRestore(result.error, result.inTrash) : result.error);
    setEditing(null);
    setMessage(isNew ? 'Đã thêm sản phẩm.' : 'Đã cập nhật sản phẩm.');
    await reload(isNew ? 1 : data.page);
  }

  /** The SKU or slug belongs to a trashed product: say so and offer to bring that one back. */
  function offerRestore(text: string, products: { id: number; name: string }[]) {
    return (
      <>
        {text}{' '}
        <button type="button" className="mt-1 rounded-lg border border-red-300 bg-white px-3 py-1.5 text-neutral-900" onClick={async () => {
          const result = await run(() => restoreProducts(products.map((item) => item.id)));
          if (!result.ok) return setFormError(result.error);
          setFormError(`Đã khôi phục ${products.map((item) => `“${item.name}” (#${item.id})`).join(', ')}. SKU/slug này thuộc sản phẩm đó: hãy đóng form để sửa sản phẩm vừa khôi phục, hoặc đổi SKU/slug ở đây rồi lưu.`);
          await reload(data.page);
        }}>Khôi phục {products.map((item) => `“${item.name}”`).join(', ')}</button>
      </>
    );
  }

  async function remove(product: Product) {
    if (!window.confirm(`Chuyển “${product.name}” vào Thùng rác? Khách sẽ không còn thấy sản phẩm này; có thể khôi phục trong mục Thùng rác.`)) return;
    const result = await run(() => removeProduct(product.id));
    if (!result.ok) return setMessage(result.error);
    setMessage('Đã chuyển sản phẩm vào Thùng rác.');
    if (!selection.all) setSelection({ all: false, ids: selection.ids.filter((id) => id !== product.id) });
    await reload(data.page);
  }

  function start(action: BulkAction) {
    setJob({ action, target: selectionRequest(selection, applied), expected: selectedCount(selection, data.total_items) });
  }

  function clearFilters() {
    setFilter(NO_FILTER);
    reload(1, NO_FILTER);
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-brand-600">Quản trị catalog</p>
          <h1 className="text-3xl font-bold tracking-tight">Sản phẩm</h1>
          <p className="mt-1 text-sm text-neutral-500">{data.total_items.toLocaleString('vi-VN')} sản phẩm · {categories.length} danh mục · {rooms.length} phòng</p>
        </div>
        <button className="inline-flex items-center justify-center gap-2 rounded-xl bg-neutral-900 px-4 py-2.5 text-sm font-semibold text-white shadow-sm disabled:opacity-50" disabled={busy} onClick={() => openForm('new')}>
          <Plus className="h-4 w-4" /> Thêm sản phẩm
        </button>
      </header>

      {message && <div className="mb-5 flex items-center justify-between rounded-xl border bg-white px-4 py-3 text-sm shadow-sm" role="status"><span>{message}</span><button onClick={() => setMessage('')} aria-label="Đóng thông báo"><X className="h-4 w-4" /></button></div>}

      <ExcelTools disabled={busy} onApplied={(text) => { setMessage(text); setSelection(NOTHING); reload(1); }} />

      <form className="mb-5 grid gap-3 rounded-2xl border bg-white p-4 shadow-sm md:grid-cols-2 lg:grid-cols-[1fr_180px_180px_160px_auto]" onSubmit={(event) => { event.preventDefault(); reload(1, { ...filter }); }}>
        <label className="relative">
          <span className="sr-only">Tìm sản phẩm</span>
          <Search className="absolute left-3 top-3 h-4 w-4 text-neutral-400" />
          <input className="w-full rounded-xl border py-2.5 pl-9 pr-3 text-sm outline-none focus:border-neutral-700" placeholder="Tên, mô tả hoặc SKU" maxLength={100} value={filter.search} onChange={(event) => setFilter({ ...filter, search: event.target.value })} />
        </label>
        <label><span className="sr-only">Danh mục</span><select className="w-full rounded-xl border px-3 py-2.5 text-sm" value={filter.category} onChange={(event) => setFilter({ ...filter, category: event.target.value })}><option value="">Tất cả danh mục</option>{categories.map((item) => <option key={item.id} value={item.slug}>{item.name}</option>)}</select></label>
        <label><span className="sr-only">Phòng</span><select className="w-full rounded-xl border px-3 py-2.5 text-sm" value={filter.room} onChange={(event) => setFilter({ ...filter, room: event.target.value })}><option value="">Tất cả phòng</option>{rooms.map((item) => <option key={item.id} value={item.slug}>{item.name}</option>)}</select></label>
        <label><span className="sr-only">Ẩn hoặc hiện</span><select className="w-full rounded-xl border px-3 py-2.5 text-sm" value={filter.status} onChange={(event) => setFilter({ ...filter, status: event.target.value })}><option value="">Đang hiện và ẩn</option><option value="visible">Đang hiện</option><option value="hidden">Đang ẩn</option></select></label>
        <div className="flex gap-2">
          <button className="rounded-xl bg-neutral-900 px-4 py-2.5 text-sm font-medium text-white" disabled={busy}>Lọc</button>
          {Object.values(filter).some(Boolean) && <button type="button" className="rounded-xl border px-3 py-2.5 text-sm" onClick={clearFilters}>Xóa lọc</button>}
        </div>
      </form>

      <SelectionBar selection={selection} total={data.total_items} onChange={setSelection}>
        <button type="button" className={bulkButton} disabled={busy} onClick={() => start('hide')}><EyeOff className="h-3.5 w-3.5" aria-hidden /> Ẩn</button>
        <button type="button" className={bulkButton} disabled={busy} onClick={() => start('show')}><Eye className="h-3.5 w-3.5" aria-hidden /> Hiện</button>
        <button type="button" className={bulkButton} disabled={busy} onClick={() => start('category')}><FolderInput className="h-3.5 w-3.5" aria-hidden /> Đổi danh mục</button>
        <button type="button" className={bulkButton} disabled={busy} onClick={() => start('discount')}><Percent className="h-3.5 w-3.5" aria-hidden /> Giảm giá</button>
        <button type="button" className={bulkButton} disabled={busy} onClick={() => start('undo_discount')}><Undo2 className="h-3.5 w-3.5" aria-hidden /> Bỏ giảm giá</button>
        <button type="button" className={dangerButton} disabled={busy} onClick={() => start('trash')}><Trash2 className="h-3.5 w-3.5" aria-hidden /> Chuyển vào Thùng rác</button>
      </SelectionBar>

      <div className="overflow-hidden rounded-2xl border bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-[820px] w-full text-left text-sm">
            <thead className="border-b bg-neutral-50 text-xs uppercase tracking-wide text-neutral-500"><tr><th className="w-10 py-3 pl-4" scope="col"><input type="checkbox" className="block h-4 w-4" aria-label="Chọn cả trang" disabled={!data.items.length} checked={!!data.items.length && pageIds.every((id) => isSelected(selection, id))} onChange={() => setSelection(togglePage(selection, pageIds))} /></th><th className="px-4 py-3" scope="col">Sản phẩm</th><th className="px-4 py-3" scope="col">Danh mục</th><th className="px-4 py-3" scope="col">Giá bán</th><th className="px-4 py-3" scope="col">Trạng thái</th><th className="px-4 py-3 text-right" scope="col">Thao tác</th></tr></thead>
            <tbody className="divide-y">
              {data.items.map((product) => (
                <tr className="transition hover:bg-neutral-50" key={product.id}>
                  <td className="w-10 py-3 pl-4"><input type="checkbox" className="block h-4 w-4" aria-label={`Chọn ${product.name}`} checked={isSelected(selection, product.id)} onChange={() => setSelection(toggleOne(selection, product.id, pageIds))} /></td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <div className="relative h-14 w-14 shrink-0 overflow-hidden rounded-xl bg-neutral-100">
                        {product.primary_image_url ? <Image src={product.primary_image_url} alt="" fill sizes="56px" className="object-cover" /> : <Package className="m-4 h-6 w-6 text-neutral-400" />}
                      </div>
                      <div className="min-w-0"><p className="max-w-md truncate font-semibold text-neutral-900">{product.name}</p><p className="mt-0.5 text-xs text-neutral-400">#{product.id} · {product.sku || 'Chưa có SKU'}</p></div>
                    </div>
                  </td>
                  <td className="px-4 py-3"><span className="rounded-lg bg-neutral-100 px-2.5 py-1 text-xs font-medium">{product.category_name || 'Chưa gán'}</span></td>
                  <td className="whitespace-nowrap px-4 py-3 font-semibold">{formatUSD(product.price)}{Number(product.original_price) > Number(product.price) && Number(product.price) > 0 && <del className="block text-xs font-normal text-neutral-500">{formatUSD(product.original_price)}</del>}</td>
                  <td className="px-4 py-3"><span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${product.in_stock ? 'bg-emerald-50 text-emerald-700' : 'bg-neutral-100 text-neutral-500'}`}>{product.in_stock ? 'Còn hàng' : 'Hết hàng'}</span>{product.is_hidden && <span className="ml-1.5 inline-flex rounded-full bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800">Đang ẩn</span>}</td>
                  <td className="px-4 py-3"><div className="flex justify-end gap-2"><button className="inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-medium hover:bg-neutral-50 disabled:opacity-50" disabled={busy} onClick={() => openForm(product)}><Pencil className="h-3.5 w-3.5" /> Sửa</button><button className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50 disabled:opacity-50" disabled={busy} onClick={() => remove(product)}><Trash2 className="h-3.5 w-3.5" /> Xóa</button></div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!data.items.length && <div className="grid place-items-center gap-2 px-4 py-16 text-center text-neutral-500"><Package className="h-9 w-9" /><p>Không tìm thấy sản phẩm phù hợp.</p></div>}
      </div>

      <nav className="mt-5 flex items-center justify-between text-sm" aria-label="Phân trang">
        <button className="rounded-xl border bg-white px-4 py-2 disabled:opacity-40" disabled={busy || data.page <= 1} onClick={() => reload(data.page - 1)}>← Trước</button>
        <span className="text-neutral-500">Trang <strong className="text-neutral-900">{data.page}</strong> / {data.total_pages}</span>
        <button className="rounded-xl border bg-white px-4 py-2 disabled:opacity-40" disabled={busy || data.page >= data.total_pages} onClick={() => reload(data.page + 1)}>Sau →</button>
      </nav>

      {job && <BulkDialog job={job} categories={categories} onClose={() => setJob(null)} onApplied={(text) => { setJob(null); setSelection(NOTHING); setMessage(text); window.scrollTo({ top: 0 }); reload(data.page); }} />}
      {editing && <ProductForm product={editing === 'new' ? undefined : editing} categories={categories} rooms={rooms} busy={busy} error={formError} onCancel={() => setEditing(null)} onSave={save} />}
    </div>
  );
}
