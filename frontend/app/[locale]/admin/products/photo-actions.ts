'use server';

import { headers } from 'next/headers';
import { readSecret, requireAdmin } from '@/lib/admin-auth.mjs';
import { MAX_PHOTO_BYTES } from '@/lib/photo-files.mjs';
import { PhotoMatches } from '@/types/product';

const base = process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000';

/** `stop`: every other photo would fail for the same reason. */
export type PhotoResult<T> = { ok: true; data: T } | { ok: false; error: string; stop?: boolean };

/** The backend's messages are already written for the shop owner. */
async function send<T>(path: string, body: ArrayBuffer | string): Promise<PhotoResult<T>> {
  const key = readSecret('ADMIN_API_KEY');
  if (!key) return { ok: false, error: 'ADMIN_API_KEY chưa được cấu hình.', stop: true };
  try {
    const response = await fetch(`${base}/api/products/admin/photos${path}`, {
      method: 'POST',
      headers: { 'Content-Type': typeof body === 'string' ? 'application/json' : 'application/octet-stream', 'X-Admin-Key': key },
      body,
      cache: 'no-store',
    });
    if (response.ok) return { ok: true, data: await response.json() };
    const detail = (await response.json().catch(() => null))?.detail;
    const explained = [400, 404, 409, 413, 502, 503].includes(response.status) && typeof detail === 'string';
    return {
      ok: false,
      error: explained ? detail : `Yêu cầu thất bại (${response.status}). Vui lòng thử lại.`,
      stop: response.status === 503 || response.status === 401,
    };
  } catch {
    return { ok: false, error: 'Không thể kết nối tới backend.' };
  }
}

export async function uploadPhoto(form: FormData): Promise<PhotoResult<{ url: string }>> {
  requireAdmin((await headers()).get('authorization'));
  const file = form.get('file');
  if (!(file instanceof File) || !file.size) return { ok: false, error: 'Chưa chọn ảnh.' };
  if (file.size > MAX_PHOTO_BYTES) return { ok: false, error: 'Ảnh quá lớn (tối đa 1,8 MB sau khi thu nhỏ).' };
  return send('', await file.arrayBuffer());
}

export async function matchPhotos(names: string[]): Promise<PhotoResult<PhotoMatches>> {
  requireAdmin((await headers()).get('authorization'));
  return send('/match', JSON.stringify({ names }));
}

export async function attachPhotos(productId: number, sku: string, mode: 'add' | 'replace', urls: string[]): Promise<PhotoResult<{ image_count: number }>> {
  requireAdmin((await headers()).get('authorization'));
  return send('/attach', JSON.stringify({ product_id: productId, sku, mode, urls }));
}
