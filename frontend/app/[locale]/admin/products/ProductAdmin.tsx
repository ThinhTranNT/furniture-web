'use client';

import { useState } from 'react';
import { getProducts } from '@/lib/api';
import { Category, Product, ProductListResponse, Room } from '@/types/product';
import { removeProduct, saveProduct } from './actions';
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
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  async function reload(page = 1, query = search) {
    try {
      setData(await getProducts({ limit: 10, page, search: query }));
    } catch {
      setMessage('Không thể tải danh sách sản phẩm.');
    }
  }

  async function save(payload: unknown) {
    setBusy(true);
    const result = await saveProduct(payload, editing === 'new' ? undefined : editing?.id);
    setBusy(false);
    if (!result.ok) return setMessage(result.error);
    setEditing(null);
    setMessage('Đã lưu sản phẩm.');
    await reload(data.page);
  }

  async function remove(id: number) {
    if (!window.confirm('Xóa sản phẩm này?')) return;
    setBusy(true);
    const result = await removeProduct(id);
    setBusy(false);
    if (!result.ok) return setMessage(result.error);
    setMessage('Đã xóa sản phẩm.');
    await reload(data.items.length === 1 && data.page > 1 ? data.page - 1 : data.page);
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-10">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold">Quản lý sản phẩm</h1>
        <button className="rounded bg-neutral-900 px-4 py-2 text-white disabled:opacity-50" disabled={busy} onClick={() => setEditing('new')}>
          Thêm sản phẩm
        </button>
      </div>

      {message && <p className="mb-4 rounded bg-neutral-100 p-3 text-sm" role="status">{message}</p>}

      <form className="mb-4 flex gap-2" onSubmit={(event) => { event.preventDefault(); reload(1); }}>
        <label className="sr-only" htmlFor="admin-product-search">Tìm sản phẩm</label>
        <input id="admin-product-search" className="w-full rounded border p-2" placeholder="Tìm sản phẩm" value={search} onChange={(event) => setSearch(event.target.value)} />
        <button className="rounded border px-4" disabled={busy}>Tìm</button>
      </form>

      <div className="overflow-x-auto rounded border bg-white">
        <table className="w-full text-left text-sm">
          <thead><tr className="border-b"><th className="p-3" scope="col">Tên</th><th scope="col">Giá</th><th scope="col">Trạng thái</th><th scope="col"><span className="sr-only">Thao tác</span></th></tr></thead>
          <tbody>
            {data.items.map((product) => (
              <tr className="border-b" key={product.id}>
                <td className="p-3">{product.name}</td>
                <td>{Number(product.price).toLocaleString('vi-VN')} ₫</td>
                <td>{product.in_stock ? 'Còn hàng' : 'Hết hàng'}</td>
                <td className="space-x-2 p-3 text-right">
                  <button disabled={busy} onClick={() => setEditing(product)}>Sửa</button>
                  <button className="text-red-600" disabled={busy} onClick={() => remove(product.id)}>Xóa</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-4 flex justify-between">
        <button disabled={busy || data.page <= 1} onClick={() => reload(data.page - 1)}>← Trước</button>
        <span>{data.page}/{data.total_pages}</span>
        <button disabled={busy || data.page >= data.total_pages} onClick={() => reload(data.page + 1)}>Sau →</button>
      </div>

      {editing && (
        <ProductForm
          product={editing === 'new' ? undefined : editing}
          categories={categories}
          rooms={rooms}
          busy={busy}
          onCancel={() => setEditing(null)}
          onSave={save}
        />
      )}
    </div>
  );
}
