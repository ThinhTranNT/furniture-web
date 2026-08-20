'use server';

import { ProductListResponse, ProductQueryParams } from '@/types/product';
import { headers } from 'next/headers';
import { readSecret, requireAdmin } from '@/lib/admin-auth.mjs';

const base = process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000';

export type ActionResult = { ok: true } | { ok: false; error: string };
export type LoadResult = { ok: true; data: ProductListResponse } | { ok: false; error: string };

export async function loadProducts(params: ProductQueryParams = {}): Promise<LoadResult> {
  requireAdmin((await headers()).get('authorization'));
  const key = readSecret('ADMIN_API_KEY');
  if (!key) return { ok: false, error: 'ADMIN_API_KEY chưa được cấu hình.' };
  const query = new URLSearchParams();
  for (const [name, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') query.set(name, String(value));
  }
  try {
    const response = await fetch(`${base}/api/products/admin?${query}`, {
      headers: { 'X-Admin-Key': key },
      cache: 'no-store',
    });
    if (response.ok) return { ok: true, data: await response.json() };
    return { ok: false, error: `Không thể tải sản phẩm (${response.status}).` };
  } catch {
    return { ok: false, error: 'Không thể kết nối tới backend.' };
  }
}

async function write(path: string, method: string, body?: unknown): Promise<ActionResult> {
  const key = readSecret('ADMIN_API_KEY');
  if (!key) return { ok: false, error: 'ADMIN_API_KEY chưa được cấu hình.' };

  try {
    const response = await fetch(`${base}${path}`, {
      method,
      headers: { 'Content-Type': 'application/json', 'X-Admin-Key': key },
      body: body ? JSON.stringify(body) : undefined,
      cache: 'no-store',
    });
    if (response.ok) return { ok: true };

    const data = await response.json().catch(() => null);
    return {
      ok: false,
      error: typeof data?.detail === 'string' ? data.detail : `Yêu cầu thất bại (${response.status}).`,
    };
  } catch {
    return { ok: false, error: 'Không thể kết nối tới backend.' };
  }
}

export async function saveProduct(product: unknown, id?: number) {
  requireAdmin((await headers()).get('authorization'));
  return write(id ? `/api/products/${id}` : '/api/products', id ? 'PATCH' : 'POST', product);
}

export async function removeProduct(id: number) {
  requireAdmin((await headers()).get('authorization'));
  return write(`/api/products/${id}`, 'DELETE');
}
