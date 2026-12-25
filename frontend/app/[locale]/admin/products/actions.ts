'use server';

import { ExcelAction, ExcelCounts, ExcelPreview, ProductListResponse, ProductQueryParams } from '@/types/product';
import { headers } from 'next/headers';
import { describeError } from '@/lib/admin-errors.mjs';
import { checkExcelFile } from '@/lib/excel-upload.mjs';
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
    return { ok: false, error: describeError(response.status, data) };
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

export type ExcelResult<T> = { ok: true; data: T } | { ok: false; error: string };

/** Send an Excel request to the backend, whose messages are already written for the shop owner. */
async function excel<T>(path: string, read: (response: Response) => Promise<T>, form?: FormData): Promise<ExcelResult<T>> {
  requireAdmin((await headers()).get('authorization'));
  const key = readSecret('ADMIN_API_KEY');
  if (!key) return { ok: false, error: 'ADMIN_API_KEY chưa được cấu hình.' };

  const file = form?.get('file');
  if (form) {
    const problem = file instanceof File ? checkExcelFile(file) : 'Chưa chọn file Excel.';
    if (problem) return { ok: false, error: problem };
  }
  try {
    const response = await fetch(`${base}/api/products/admin/excel/${path}`, {
      method: form ? 'POST' : 'GET',
      headers: { 'Content-Type': 'application/octet-stream', 'X-Admin-Key': key },
      body: file instanceof File ? await file.arrayBuffer() : undefined,
      cache: 'no-store',
    });
    if (response.ok) return { ok: true, data: await read(response) };
    const data = await response.json().catch(() => null);
    const explained = [400, 409, 413, 503].includes(response.status) && typeof data?.detail === 'string';
    return { ok: false, error: explained ? data.detail : describeError(response.status, data) };
  } catch {
    return { ok: false, error: 'Không thể kết nối tới backend.' };
  }
}

// These arguments come from the browser, so only the two known words may reach the address.
const excelAction = (action: ExcelAction) => (action === 'delete' ? 'delete' : 'import');
const readBytes = async (response: Response) => new Uint8Array(await response.arrayBuffer());

export async function downloadExcel(kind: 'template' | 'export') {
  return excel(kind === 'template' ? 'template' : 'export', readBytes);
}

export async function exportBeforeDelete(form: FormData) {
  return excel('delete/export', readBytes, form);
}

export async function previewExcel(action: ExcelAction, form: FormData) {
  return excel(`${excelAction(action)}/preview`, (response) => response.json() as Promise<ExcelPreview>, form);
}

export async function applyExcel(action: ExcelAction, form: FormData, fingerprint: string) {
  const query = new URLSearchParams({ fingerprint });
  return excel(`${excelAction(action)}/apply?${query}`, (response) => response.json() as Promise<ExcelCounts>, form);
}
