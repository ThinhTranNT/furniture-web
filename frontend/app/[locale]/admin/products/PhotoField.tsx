'use client';

import { Dispatch, SetStateAction, useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, ImagePlus, RotateCw, Star, X } from 'lucide-react';
import { HEIC_HELP, MAX_PRODUCT_PHOTOS, PHOTO_ACCEPT } from '@/lib/photo-files.mjs';
import { shrinkAndUpload } from './upload-photo';

/** A photo in the form. It has a url once it is stored; the product itself only changes on save. */
export type FormPhoto = { key: string; url?: string; file?: File; preview?: string; error?: string };

let lastKey = 0;
const nextKey = () => String(++lastKey);
export const storedPhoto = (url: string): FormPhoto => ({ key: nextKey(), url });

const toolClass = 'grid h-10 flex-1 place-items-center rounded-lg border bg-white hover:bg-neutral-50 disabled:opacity-30';
const wideClass = 'flex min-h-10 items-center justify-center gap-1.5 rounded-lg border bg-white px-2 text-xs font-medium hover:bg-neutral-50 disabled:opacity-30';

export default function PhotoField({ photos, setPhotos, onChanged, disabled }: {
  photos: FormPhoto[];
  setPhotos: Dispatch<SetStateAction<FormPhoto[]>>;
  onChanged: () => void;
  disabled: boolean;
}) {
  const [dragging, setDragging] = useState(false);
  const [notice, setNotice] = useState('');
  // Photos still in the form; one removed while waiting is not uploaded.
  const current = useRef(photos);
  const queue = useRef(Promise.resolve());
  const previews = useRef<string[]>([]);
  useEffect(() => { current.current = photos; }, [photos]);

  useEffect(() => {
    // A photo dropped beside the box would otherwise open in the tab and lose the form.
    const ignore = (event: DragEvent) => event.preventDefault();
    window.addEventListener('dragover', ignore);
    window.addEventListener('drop', ignore);
    const urls = previews.current;
    return () => {
      window.removeEventListener('dragover', ignore);
      window.removeEventListener('drop', ignore);
      current.current = [];
      urls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, []);

  function upload(added: FormPhoto[]) {
    for (const { key, file } of added) {
      queue.current = queue.current.then(async () => {
        if (!file || !current.current.some((photo) => photo.key === key)) return;
        const result = await shrinkAndUpload(file);
        setPhotos((list) => list.map((photo) => (photo.key !== key ? photo
          : result.ok ? { ...photo, url: result.data.url, file: undefined } : { ...photo, error: result.error })));
      });
    }
  }

  function add(files: File[]) {
    if (!files.length || disabled) return;
    const room = Math.max(0, MAX_PRODUCT_PHOTOS - photos.length);
    setNotice(files.length > room ? `Mỗi sản phẩm tối đa ${MAX_PRODUCT_PHOTOS} ảnh; đã bỏ qua ${files.length - room} ảnh.` : '');
    const added = files.slice(0, room).map((file) => {
      const preview = URL.createObjectURL(file);
      previews.current.push(preview);
      return { key: nextKey(), file, preview };
    });
    current.current = [...photos, ...added];
    setPhotos(current.current);
    onChanged();
    upload(added);
  }

  function retry(photo: FormPhoto) {
    setPhotos((list) => list.map((item) => (item.key === photo.key ? { ...item, error: undefined } : item)));
    upload([photo]);
  }

  function move(from: number, to: number) {
    setPhotos((list) => {
      const next = [...list];
      next.splice(to, 0, ...next.splice(from, 1));
      return next;
    });
    onChanged();
  }

  function remove(key: string) {
    setPhotos((list) => list.filter((photo) => photo.key !== key));
    onChanged();
  }

  const uploading = photos.filter((photo) => !photo.url && !photo.error).length;
  return (
    <div className="grid gap-3">
      <div
        onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => { event.preventDefault(); setDragging(false); add([...event.dataTransfer.files]); }}
        className={`grid gap-2 rounded-xl border-2 border-dashed p-4 ${dragging ? 'border-neutral-900 bg-neutral-100' : 'border-neutral-300'}`}
      >
        <label className="grid gap-2 text-sm font-medium">
          <span className="inline-flex items-center gap-2"><ImagePlus className="h-4 w-4" aria-hidden /> Chọn ảnh từ máy hoặc kéo thả vào đây</span>
          <input type="file" multiple accept={PHOTO_ACCEPT} disabled={disabled} onChange={(event) => { add([...(event.target.files || [])]); event.target.value = ''; }} className="w-full min-w-0 text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-neutral-900 file:px-4 file:py-2 file:text-sm file:font-medium file:text-white" />
        </label>
        <p className="text-xs text-neutral-500">JPG, PNG hoặc WebP; ảnh lớn được tự thu nhỏ. {HEIC_HELP}</p>
      </div>
      <p role="status" className={uploading || notice ? 'text-sm text-neutral-600' : 'sr-only'}>{[uploading ? `Đang tải ${uploading} ảnh…` : '', notice].filter(Boolean).join(' ')}</p>

      {photos.length > 0 && (
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5" aria-label="Ảnh của sản phẩm">
          {photos.map((photo, index) => {
            const label = `ảnh ${index + 1}`;
            return (
              <li key={photo.key} className={`grid content-start gap-2 rounded-xl border p-2 ${photo.error ? 'border-red-300 bg-red-50' : 'bg-neutral-50'}`}>
                <div className="relative aspect-square overflow-hidden rounded-lg bg-neutral-200">
                  {/* A plain img, because it also shows files that are not uploaded yet. */}
                  <img src={photo.preview || photo.url} alt={`Ảnh ${index + 1}`} loading="lazy" className={`h-full w-full object-cover ${photo.url ? '' : 'opacity-50'}`} />
                  {index === 0 && <span className="absolute left-1 top-1 rounded-md bg-neutral-900 px-2 py-0.5 text-xs font-medium text-white">Ảnh chính</span>}
                  {!photo.url && !photo.error && <span className="absolute inset-x-0 bottom-0 bg-white/90 py-1 text-center text-xs font-medium">Đang tải…</span>}
                </div>
                {photo.error && <p role="alert" className="text-xs font-medium text-red-700 [overflow-wrap:anywhere]">{photo.file?.name}: {photo.error}</p>}
                <div className="flex gap-1">
                  <button type="button" className={toolClass} disabled={disabled || index === 0} onClick={() => move(index, index - 1)} aria-label={`Đưa ${label} lên trước`}><ArrowLeft className="h-4 w-4" /></button>
                  <button type="button" className={toolClass} disabled={disabled || index === photos.length - 1} onClick={() => move(index, index + 1)} aria-label={`Đưa ${label} ra sau`}><ArrowRight className="h-4 w-4" /></button>
                  <button type="button" className={`${toolClass} text-red-600`} disabled={disabled} onClick={() => remove(photo.key)} aria-label={`Bỏ ${label}`}><X className="h-4 w-4" /></button>
                </div>
                {photo.error
                  ? <button type="button" className={wideClass} disabled={disabled} onClick={() => retry(photo)}><RotateCw className="h-3.5 w-3.5" aria-hidden /> Thử lại</button>
                  : index > 0 && <button type="button" className={wideClass} disabled={disabled} onClick={() => move(index, 0)} aria-label={`Đặt ${label} làm ảnh chính`}><Star className="h-3.5 w-3.5" aria-hidden /> Làm ảnh chính</button>}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
