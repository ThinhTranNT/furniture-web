'use client';

import { useState } from 'react';
import { Category, Product, Room } from '@/types/product';

export default function ProductForm({
  product,
  categories,
  rooms,
  busy,
  onCancel,
  onSave,
}: {
  product?: Product;
  categories: Category[];
  rooms: Room[];
  busy: boolean;
  onCancel: () => void;
  onSave: (value: unknown) => void;
}) {
  const [roomIds, setRoomIds] = useState(product?.rooms.map((room) => room.id) || []);
  const [imageUrls, setImageUrls] = useState(product?.images.map((image) => image.image_url).join('\n') || '');

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const images = imageUrls.split('\n').map((url) => url.trim()).filter(Boolean).map((image_url, index) => ({
      image_url,
      is_primary: index === 0,
      display_order: index,
    }));
    onSave({
      name: form.get('name'),
      slug: form.get('slug'),
      description: form.get('description') || null,
      price: Number(form.get('price')),
      original_price: form.get('original_price') ? Number(form.get('original_price')) : null,
      category_id: form.get('category_id') ? Number(form.get('category_id')) : null,
      room_ids: roomIds,
      images,
      in_stock: form.has('in_stock'),
      is_featured: form.has('is_featured'),
      is_best_seller: form.has('is_best_seller'),
    });
  }

  const inputClass = 'rounded border p-2';
  return (
    <div className="fixed inset-0 z-[60] overflow-auto bg-black/40 p-4" role="dialog" aria-modal="true" aria-labelledby="product-form-title">
      <form onSubmit={submit} className="mx-auto grid max-w-2xl gap-3 rounded bg-white p-6">
        <h2 id="product-form-title" className="text-xl font-bold">{product ? 'Sửa' : 'Thêm'} sản phẩm</h2>

        <label className="grid gap-1">Tên<input name="name" required maxLength={255} className={inputClass} defaultValue={product?.name} /></label>
        <label className="grid gap-1">Slug<input name="slug" required maxLength={255} className={inputClass} defaultValue={product?.slug} /></label>
        <label className="grid gap-1">Mô tả<textarea name="description" className={inputClass} defaultValue={product?.description || ''} /></label>
        <label className="grid gap-1">Giá<input name="price" required type="number" min="0" className={inputClass} defaultValue={product?.price || 0} /></label>
        <label className="grid gap-1">Giá gốc<input name="original_price" type="number" min="0" className={inputClass} defaultValue={product?.original_price || ''} /></label>
        <label className="grid gap-1">Danh mục<select name="category_id" className={inputClass} defaultValue={product?.category_id || ''}><option value="">Không danh mục</option>{categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>

        <fieldset className="grid grid-cols-2 gap-2 rounded border p-3">
          <legend className="px-1">Phòng</legend>
          {rooms.map((room) => <label key={room.id}><input type="checkbox" checked={roomIds.includes(room.id)} onChange={(event) => setRoomIds(event.target.checked ? [...roomIds, room.id] : roomIds.filter((id) => id !== room.id))} /> {room.name}</label>)}
        </fieldset>

        <label className="grid gap-1">URL ảnh — mỗi dòng một ảnh, dòng đầu là ảnh đại diện<textarea className={`${inputClass} min-h-28`} value={imageUrls} onChange={(event) => setImageUrls(event.target.value)} placeholder="https://example.com/image.jpg" /></label>

        <div className="flex flex-wrap gap-4">
          <label><input name="in_stock" type="checkbox" defaultChecked={product?.in_stock ?? true} /> Còn hàng</label>
          <label><input name="is_featured" type="checkbox" defaultChecked={product?.is_featured} /> Nổi bật</label>
          <label><input name="is_best_seller" type="checkbox" defaultChecked={product?.is_best_seller} /> Bán chạy</label>
        </div>

        <div className="flex justify-end gap-2">
          <button type="button" disabled={busy} onClick={onCancel}>Hủy</button>
          <button disabled={busy} className="rounded bg-neutral-900 px-4 py-2 text-white disabled:opacity-50">{busy ? 'Đang lưu…' : 'Lưu'}</button>
        </div>
      </form>
    </div>
  );
}
