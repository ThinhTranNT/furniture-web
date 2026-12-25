import { headers } from 'next/headers';
import { readSecret, requireAdmin } from '@/lib/admin-auth.mjs';

const base = process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000';

export const PERIODS = ['7', '30', '90'] as const;
export type Period = (typeof PERIODS)[number];

export interface ContactClickReport {
  first_day: string;
  last_day: string;
  items: {
    product_id: number;
    name: string;
    sku: string | null;
  is_hidden: boolean;
    whatsapp: number;
    telegram: number;
    zalo: number;
    total: number;
  }[];
}

export async function loadReport(days: Period): Promise<ContactClickReport> {
  requireAdmin((await headers()).get('authorization'));
  const key = readSecret('ADMIN_API_KEY');
  if (!key) throw new Error('ADMIN_API_KEY chưa được cấu hình.');
  const response = await fetch(`${base}/api/contact-clicks/admin?days=${days}`, {
    headers: { 'X-Admin-Key': key },
    cache: 'no-store',
  });
  if (!response.ok) throw new Error(`Không thể tải lượt bấm liên hệ (${response.status}).`);
  return response.json();
}
