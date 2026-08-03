'use server';

const base = process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000';

export type ActionResult = { ok: true } | { ok: false; error: string };

async function write(path: string, method: string, body?: unknown): Promise<ActionResult> {
  const key = process.env.ADMIN_API_KEY;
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
  return write(id ? `/api/products/${id}` : '/api/products', id ? 'PATCH' : 'POST', product);
}

export async function removeProduct(id: number) { return write(`/api/products/${id}`, 'DELETE'); }
