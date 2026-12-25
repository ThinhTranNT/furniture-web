'use client';

import { useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import { SUB_CATEGORIES } from '@/lib/constants';
import { EXTERNAL_IMAGE_HOSTS, isDisplayableImage } from '@/lib/image-hosts.mjs';
import { applyVariantPrices, variantRows } from '@/lib/variant-prices.mjs';
import { Category, LanguageCode, Product, ProductTranslation, Room } from '@/types/product';
import PhotoField, { FormPhoto, storedPhoto } from './PhotoField';

const LANGUAGES: { code: LanguageCode; label: string }[] = [
  { code: 'vi', label: 'Tiếng Việt' },
  { code: 'en', label: 'English' },
  { code: 'km', label: 'ភាសាខ្មែរ' },
];

export default function ProductForm({
  product,
  categories,
  rooms,
  busy,
  error,
  onCancel,
  onSave,
}: {
  product?: Product;
  categories: Category[];
  rooms: Room[];
  busy: boolean;
  error: React.ReactNode;
  onCancel: () => void;
  onSave: (value: unknown) => void;
}) {
  const [roomIds, setRoomIds] = useState(product?.rooms.map((room) => room.id) || []);
  const [photos, setPhotos] = useState<FormPhoto[]>(() =>
    // The first photo is the cover, so list the current cover first.
    [...(product?.images || [])].sort((a, b) => Number(b.is_primary) - Number(a.is_primary)).map((image) => storedPhoto(image.image_url)),
  );
  const [categoryId, setCategoryId] = useState(product?.category_id ? String(product.category_id) : '');
  const [subCategory, setSubCategory] = useState(product?.sub_category || '');
  const categorySlug = categories.find((category) => String(category.id) === categoryId)?.slug;
  const subCategories = SUB_CATEGORIES.filter((item) => item.category === categorySlug);
  // Keep a stored value this list does not know; otherwise saving would silently erase it.
  if (subCategory && !subCategories.some((item) => item.slug === subCategory)) {
    subCategories.push({ slug: subCategory, label: subCategory, category: categorySlug || '' });
  }
  const variants = variantRows(product);
  const [variantErrors, setVariantErrors] = useState<Record<string, string>>({});
  const [imageError, setImageError] = useState('');
  const dialog = useRef<HTMLDialogElement>(null);
  const changed = useRef(false);

  // A modal <dialog> keeps keyboard focus inside the form and handles Escape.
  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  function requestClose() {
    if (busy || (changed.current && !window.confirm('Bỏ các thay đổi chưa lưu?'))) return;
    onCancel();
  }

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const pasted = String(form.get('photo_urls') || '').split('\n').map((url) => url.trim()).filter(Boolean);
    const urls = [...photos.map((photo) => photo.url || ''), ...pasted];
    if (urls.includes('')) {
      setImageError(photos.some((photo) => photo.error) ? 'Có ảnh chưa tải được. Hãy bấm “Thử lại” hoặc bỏ ảnh đó rồi lưu.' : 'Ảnh đang tải lên. Hãy đợi xong rồi lưu.');
      return;
    }
    const known = product?.images.map((image) => image.image_url) || [];
    const hidden = urls.find((url) => !known.includes(url) && !isDisplayableImage(url, process.env.NEXT_PUBLIC_MEDIA_ORIGIN));
    setImageError(hidden ? `Website không hiển thị được ảnh này: ${hidden}. Chỉ dùng ảnh từ máy chủ media của shop (/media/products/...) hoặc ${EXTERNAL_IMAGE_HOSTS.join(', ')}.` : '');
    const edited = applyVariantPrices(product, (name) => form.get(name));
    setVariantErrors(edited.errors);
    const [invalidField] = Object.keys(edited.errors);
    if (invalidField) event.currentTarget.querySelector<HTMLInputElement>(`[name="${invalidField}"]`)?.focus();
    if (hidden || invalidField) return;
    const specs = { ...(product?.specs || {}) };
    if (variants.length) specs.variants = edited.variants;
    delete specs['Bảo hành'];
    delete specs.warranty;

    const translations = Object.fromEntries(LANGUAGES.map(({ code }) => {
      const existing = product?.translations?.[code];
      const warranty = String(form.get(`warranty_${code}`) || '').trim();
      const translationSpecs = { ...(existing?.specs || {}) };
      delete translationSpecs['Bảo hành'];
      if (warranty) translationSpecs.warranty = warranty;
      else delete translationSpecs.warranty;
      return [code, {
        name: form.get(`name_${code}`) || null,
        description: form.get(`description_${code}`) || null,
        short_description: form.get(`short_description_${code}`) || null,
        dimensions_text: form.get(`dimensions_${code}`) || null,
        material: form.get(`material_${code}`) || null,
        color: form.get(`color_${code}`) || null,
        seo_title: form.get(`seo_title_${code}`) || null,
        seo_description: form.get(`seo_description_${code}`) || null,
        specs: Object.keys(translationSpecs).length ? translationSpecs : null,
      }];
    }));

    const vi = translations.vi as ProductTranslation;

    onSave({
      name: vi.name,
      sku: form.get('sku') || null,
      slug: form.get('slug'),
      description: vi.description,
      price: Number(form.get('price')),
      original_price: form.get('original_price') ? Number(form.get('original_price')) : null,
      category_id: form.get('category_id') ? Number(form.get('category_id')) : null,
      sub_category: form.get('sub_category') || null,
      room_ids: roomIds,
      dimensions: vi.dimensions_text,
      material: vi.material,
      color: vi.color,
      rating: Number(form.get('rating')),
      specs,
      translations,
      images: urls.map((image_url, index) => ({
        image_url,
        is_primary: index === 0,
        display_order: index,
      })),
      in_stock: form.has('in_stock'),
      price_on_request: form.has('price_on_request'),
      is_new: form.has('is_new'),
      is_featured: form.has('is_featured'),
      is_best_seller: form.has('is_best_seller'),
      is_hidden: form.has('is_hidden'),
    });
  }

  const inputClass = 'w-full rounded-xl border border-neutral-300 bg-white px-3 py-2.5 text-sm outline-none transition focus:border-neutral-700 focus:ring-2 focus:ring-neutral-200';
  return (
    <dialog ref={dialog} onCancel={(event) => { if (event.target !== event.currentTarget) return; event.preventDefault(); requestClose(); }} onClose={onCancel} className="m-0 h-full max-h-none w-full max-w-none overflow-y-auto bg-neutral-950/60 p-4 backdrop-blur-sm" aria-labelledby="product-form-title">
      <form onSubmit={submit} onChange={() => { changed.current = true; }} className="mx-auto my-4 max-w-5xl overflow-hidden rounded-2xl bg-neutral-50 shadow-2xl">
        <header className="sticky top-0 z-10 flex items-center justify-between border-b bg-white px-6 py-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-neutral-400">Sản phẩm</p>
            <h2 id="product-form-title" className="text-xl font-bold">{product ? 'Sửa sản phẩm' : 'Thêm sản phẩm'}</h2>
          </div>
          <button type="button" onClick={requestClose} disabled={busy} className="rounded-full p-2 hover:bg-neutral-100" aria-label="Đóng"><X className="h-5 w-5" /></button>
        </header>

        <div className="grid gap-6 p-6 lg:grid-cols-2">
          <section className="grid content-start gap-4 rounded-2xl border bg-white p-5">
            <h3 className="font-semibold">Thông tin chính</h3>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="grid gap-1.5 text-sm font-medium">SKU<input name="sku" maxLength={100} className={inputClass} defaultValue={product?.sku || ''} /></label>
              <label className="grid gap-1.5 text-sm font-medium">Slug<input name="slug" required maxLength={255} className={inputClass} defaultValue={product?.slug || ''} /></label>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="grid gap-1.5 text-sm font-medium">Giá bán thực tế (USD)<input name="price" required type="number" min="0" className={inputClass} defaultValue={product?.price || 0} /><span className="text-xs font-normal text-neutral-400">Giá khách thanh toán; nhập 0 để hiển thị “Liên hệ”</span></label>
              <label className="grid gap-1.5 text-sm font-medium">Giá trước giảm (USD)<input name="original_price" type="number" min="0" className={inputClass} defaultValue={product?.original_price || ''} /><span className="text-xs font-normal text-neutral-400">Chỉ nhập khi sản phẩm đang giảm giá</span></label>
            </div>
            {variants.length > 0 && (
              <fieldset className="grid gap-4 rounded-xl border p-3">
                <legend className="px-1 text-sm font-medium">Giá từng tùy chọn (USD)</legend>
                <p className="text-xs text-neutral-500">Giá chính ở trên và giá từng tùy chọn được đặt riêng: đổi giá này không tự đổi giá kia. Giá tùy chọn dùng chung cho cả ba ngôn ngữ.</p>
                {variants.map((variant) => (
                  <div key={variant.index} role="group" aria-label={variant.name} className="grid gap-2 border-t pt-3">
                    <p className="text-sm font-semibold [overflow-wrap:anywhere]">{variant.name}</p>
                    <div className="grid gap-4 sm:grid-cols-2">
                      {([['price', 'Giá bán', variant.price], ['original_price', 'Giá trước giảm', variant.originalPrice]] as const).map(([key, label, value]) => {
                        const field = `variant_${key}_${variant.index}`;
                        const message = variantErrors[field];
                        return (
                          <div key={key} className="grid content-start gap-1.5">
                            <label className="grid gap-1.5 text-sm font-medium">{label}<input name={field} inputMode="numeric" autoComplete="off" className={`${inputClass} scroll-my-28 ${message ? 'border-red-600' : ''}`} defaultValue={value} aria-invalid={!!message} aria-describedby={message ? `${field}_error` : undefined} /></label>
                            {message && <p id={`${field}_error`} className="text-xs font-medium text-red-700">{message}</p>}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </fieldset>
            )}
          </section>

          <section className="grid content-start gap-4 rounded-2xl border bg-white p-5">
            <h3 className="font-semibold">Phân loại và thông số</h3>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="grid gap-1.5 text-sm font-medium">Danh mục<select name="category_id" className={inputClass} value={categoryId} onChange={(event) => { const id = event.target.value; const slug = categories.find((item) => String(item.id) === id)?.slug; setCategoryId(id); if (!SUB_CATEGORIES.some((item) => item.slug === subCategory && item.category === slug)) setSubCategory(''); }}><option value="">Không danh mục</option>{categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>
              <label className="grid gap-1.5 text-sm font-medium">Danh mục con<select name="sub_category" className={inputClass} value={subCategory} onChange={(event) => setSubCategory(event.target.value)} disabled={!subCategories.length}><option value="">{subCategories.length ? 'Chọn danh mục con' : 'Không có danh mục con'}</option>{subCategories.map((item) => <option key={item.slug} value={item.slug}>{item.label}</option>)}</select></label>
            </div>
            <label className="grid gap-1.5 text-sm font-medium">Đánh giá<input name="rating" type="number" min="0" max="5" step="0.1" className={inputClass} defaultValue={product?.rating ?? 5} /></label>
            <fieldset className="grid grid-cols-2 gap-2 rounded-xl border p-3">
              <legend className="px-1 text-sm font-medium">Phòng phù hợp</legend>
              {rooms.map((room) => <label className="flex items-center gap-2 text-sm" key={room.id}><input type="checkbox" checked={roomIds.includes(room.id)} onChange={(event) => setRoomIds(event.target.checked ? [...roomIds, room.id] : roomIds.filter((id) => id !== room.id))} /> {room.name}</label>)}
            </fieldset>
          </section>

          {LANGUAGES.map(({ code, label }) => {
            const translation = product?.translations?.[code];
            return (
              <section key={code} className="grid gap-4 rounded-2xl border bg-white p-5 lg:col-span-2">
                <h3 className="font-semibold">{label} ({code.toUpperCase()})</h3>
                <label className="grid gap-1.5 text-sm font-medium">Tên sản phẩm<input name={`name_${code}`} required={code === 'vi'} maxLength={255} className={inputClass} defaultValue={translation?.name || (code === 'vi' ? product?.name : '')} /></label>
                <label className="grid gap-1.5 text-sm font-medium">Mô tả ngắn<textarea name={`short_description_${code}`} className={`${inputClass} min-h-20 resize-y`} defaultValue={translation?.short_description || ''} /></label>
                <label className="grid gap-1.5 text-sm font-medium">Mô tả<textarea name={`description_${code}`} className={`${inputClass} min-h-36 resize-y`} defaultValue={translation?.description || (code === 'vi' ? product?.description || '' : '')} /></label>
                <div className="grid gap-4 sm:grid-cols-3">
                  <label className="grid gap-1.5 text-sm font-medium">Kích thước<input name={`dimensions_${code}`} maxLength={255} className={inputClass} defaultValue={translation?.dimensions_text || (code === 'vi' ? product?.dimensions || '' : '')} /></label>
                  <label className="grid gap-1.5 text-sm font-medium">Màu sắc<input name={`color_${code}`} maxLength={100} className={inputClass} defaultValue={translation?.color || (code === 'vi' ? product?.color || '' : '')} /></label>
                  <label className="grid gap-1.5 text-sm font-medium">Bảo hành<input name={`warranty_${code}`} maxLength={100} className={inputClass} defaultValue={String(translation?.specs?.warranty || '')} /></label>
                </div>
                <label className="grid gap-1.5 text-sm font-medium">Chất liệu<textarea name={`material_${code}`} className={`${inputClass} min-h-24 resize-y`} defaultValue={translation?.material || (code === 'vi' ? product?.material || '' : '')} /></label>
                <div className="grid gap-4 sm:grid-cols-2">
                  <label className="grid gap-1.5 text-sm font-medium">SEO title<input name={`seo_title_${code}`} maxLength={255} className={inputClass} defaultValue={translation?.seo_title || ''} /></label>
                  <label className="grid gap-1.5 text-sm font-medium">SEO description<textarea name={`seo_description_${code}`} className={`${inputClass} min-h-20 resize-y`} defaultValue={translation?.seo_description || ''} /></label>
                </div>
              </section>
            );
          })}

          <section className="grid gap-4 rounded-2xl border bg-white p-5 lg:col-span-2">
            <h3 className="font-semibold">Hình ảnh và trạng thái</h3>
            <PhotoField photos={photos} setPhotos={setPhotos} onChanged={() => { changed.current = true; setImageError(''); }} disabled={busy} />
            <label className="grid gap-1.5 text-sm font-medium">Thêm ảnh bằng URL<textarea name="photo_urls" className={`${inputClass} min-h-20 resize-y font-mono text-xs`} placeholder="Mỗi dòng một ảnh; được thêm vào sau các ảnh ở trên khi lưu" /></label>
            <div className="flex flex-wrap gap-5 text-sm">
              <label className="flex items-center gap-2"><input name="in_stock" type="checkbox" defaultChecked={product?.in_stock ?? true} /> Còn hàng</label>
              <label className="flex items-center gap-2"><input name="price_on_request" type="checkbox" defaultChecked={product?.price_on_request} /> Liên hệ để báo giá</label>
              <label className="flex items-center gap-2"><input name="is_new" type="checkbox" defaultChecked={product?.is_new} /> Mới</label>
              <label className="flex items-center gap-2"><input name="is_featured" type="checkbox" defaultChecked={product?.is_featured} /> Nổi bật</label>
              <label className="flex items-center gap-2"><input name="is_best_seller" type="checkbox" defaultChecked={product?.is_best_seller} /> Bán chạy</label>
              <label className="flex items-center gap-2"><input name="is_hidden" type="checkbox" defaultChecked={product?.is_hidden} /> Ẩn khỏi website</label>
            </div>
          </section>
        </div>

        <footer className="sticky bottom-0 flex flex-wrap items-center justify-end gap-3 border-t bg-white px-6 py-4">
          {(imageError || error) && <p role="alert" className="min-w-0 flex-1 basis-60 text-sm font-medium text-red-700 [overflow-wrap:anywhere]">{imageError || error}</p>}
          <button type="button" disabled={busy} onClick={requestClose} className="rounded-xl border px-4 py-2.5 text-sm font-medium">Hủy</button>
          <button disabled={busy} className="rounded-xl bg-neutral-900 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50">{busy ? 'Đang lưu…' : 'Lưu sản phẩm'}</button>
        </footer>
      </form>
    </dialog>
  );
}
