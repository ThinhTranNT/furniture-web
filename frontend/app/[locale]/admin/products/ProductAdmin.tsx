'use client';

import Image from 'next/image';
import { useState } from 'react';
import { Package, Pencil, Plus, Search, Trash2, X } from 'lucide-react';
import { formatUSD } from '@/lib/format';
import { Category, Product, ProductListResponse, Room } from '@/types/product';
import { ActionResult, loadProducts, removeProduct, saveProduct } from './actions';
import ExcelTools from './ExcelTools';
import ProductForm from './ProductForm';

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
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [room, setRoom] = useState('');
  const [message, setMessage] = useState('');
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  async function reload(page = 1, query = search, categorySlug = category, roomSlug = room) {
    try {
      const result = await loadProducts({ limit: 10, page, search: query, category: categorySlug, room: roomSlug });
      if (!result.ok) throw new Error(result.error);
      setData(result.data);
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
    if (!result.ok) return setFormError(result.error);
    setEditing(null);
    setMessage(isNew ? 'Đã thêm sản phẩm.' : 'Đã cập nhật sản phẩm.');
    await reload(isNew ? 1 : data.page);
  }

  async function remove(product: Product) {
    if (!window.confirm(`Xóa “${product.name}”? Thao tác này không thể hoàn tác.`)) return;
    const result = await run(() => removeProduct(product.id));
    if (!result.ok) return setMessage(result.error);
    setMessage('Đã xóa sản phẩm.');
    await reload(data.items.length === 1 && data.page > 1 ? data.page - 1 : data.page);
  }

  function clearFilters() {
    setSearch('');
    setCategory('');
    setRoom('');
    reload(1, '', '', '');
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

      <ExcelTools disabled={busy} onApplied={(text) => { setMessage(text); reload(1); }} />

      <form className="mb-5 grid gap-3 rounded-2xl border bg-white p-4 shadow-sm md:grid-cols-[1fr_200px_200px_auto]" onSubmit={(event) => { event.preventDefault(); reload(1); }}>
        <label className="relative">
          <span className="sr-only">Tìm sản phẩm</span>
          <Search className="absolute left-3 top-3 h-4 w-4 text-neutral-400" />
          <input className="w-full rounded-xl border py-2.5 pl-9 pr-3 text-sm outline-none focus:border-neutral-700" placeholder="Tên, mô tả hoặc SKU" maxLength={100} value={search} onChange={(event) => setSearch(event.target.value)} />
        </label>
        <label><span className="sr-only">Danh mục</span><select className="w-full rounded-xl border px-3 py-2.5 text-sm" value={category} onChange={(event) => setCategory(event.target.value)}><option value="">Tất cả danh mục</option>{categories.map((item) => <option key={item.id} value={item.slug}>{item.name}</option>)}</select></label>
        <label><span className="sr-only">Phòng</span><select className="w-full rounded-xl border px-3 py-2.5 text-sm" value={room} onChange={(event) => setRoom(event.target.value)}><option value="">Tất cả phòng</option>{rooms.map((item) => <option key={item.id} value={item.slug}>{item.name}</option>)}</select></label>
        <div className="flex gap-2">
          <button className="rounded-xl bg-neutral-900 px-4 py-2.5 text-sm font-medium text-white" disabled={busy}>Lọc</button>
          {(search || category || room) && <button type="button" className="rounded-xl border px-3 py-2.5 text-sm" onClick={clearFilters}>Xóa lọc</button>}
        </div>
      </form>

      <div className="overflow-hidden rounded-2xl border bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-[820px] w-full text-left text-sm">
            <thead className="border-b bg-neutral-50 text-xs uppercase tracking-wide text-neutral-500"><tr><th className="px-4 py-3" scope="col">Sản phẩm</th><th className="px-4 py-3" scope="col">Danh mục</th><th className="px-4 py-3" scope="col">Giá bán</th><th className="px-4 py-3" scope="col">Trạng thái</th><th className="px-4 py-3 text-right" scope="col">Thao tác</th></tr></thead>
            <tbody className="divide-y">
              {data.items.map((product) => (
                <tr className="transition hover:bg-neutral-50" key={product.id}>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <div className="relative h-14 w-14 shrink-0 overflow-hidden rounded-xl bg-neutral-100">
                        {product.primary_image_url ? <Image src={product.primary_image_url} alt="" fill sizes="56px" className="object-cover" /> : <Package className="m-4 h-6 w-6 text-neutral-400" />}
                      </div>
                      <div className="min-w-0"><p className="max-w-md truncate font-semibold text-neutral-900">{product.name}</p><p className="mt-0.5 text-xs text-neutral-400">#{product.id} · {product.sku || 'Chưa có SKU'}</p></div>
                    </div>
                  </td>
                  <td className="px-4 py-3"><span className="rounded-lg bg-neutral-100 px-2.5 py-1 text-xs font-medium">{product.category_name || 'Chưa gán'}</span></td>
                  <td className="whitespace-nowrap px-4 py-3 font-semibold">{formatUSD(product.price)}</td>
                  <td className="px-4 py-3"><span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${product.in_stock ? 'bg-emerald-50 text-emerald-700' : 'bg-neutral-100 text-neutral-500'}`}>{product.in_stock ? 'Còn hàng' : 'Hết hàng'}</span></td>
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

      {editing && <ProductForm product={editing === 'new' ? undefined : editing} categories={categories} rooms={rooms} busy={busy} error={formError} onCancel={() => setEditing(null)} onSave={save} />}
    </div>
  );
}
