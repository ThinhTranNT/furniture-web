import Link from 'next/link';
import { ContactClickReport, loadReport, PERIODS } from './report';

const CHANNELS = [
  { key: 'whatsapp', label: 'WhatsApp' },
  { key: 'telegram', label: 'Telegram' },
  { key: 'zalo', label: 'Zalo' },
  { key: 'total', label: 'Tổng' },
] as const;

const number = (value: number) => value.toLocaleString('vi-VN');
const day = (iso: string) => iso.split('-').reverse().join('/');
const sum = (items: ContactClickReport['items'], key: (typeof CHANNELS)[number]['key']) =>
  items.reduce((total, item) => total + item[key], 0);

export default async function ContactClicksPage({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string }>;
  searchParams: Promise<{ days?: string | string[] }>;
}) {
  const { locale } = await params;
  const requested = (await searchParams).days;
  const days = PERIODS.find((period) => period === requested) ?? '7';
  const { first_day, last_day, items } = await loadReport(days);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-brand-600">Quản trị catalog</p>
          <h1 className="text-3xl font-bold tracking-tight">Lượt bấm liên hệ</h1>
          <p className="mt-1 text-sm text-neutral-500">Từ {day(first_day)} đến {day(last_day)}, theo giờ Campuchia</p>
        </div>
        <nav aria-label="Khoảng thời gian" className="flex gap-2">
          {PERIODS.map((period) => (
            <Link key={period} href={`/${locale}/admin/products/contact-clicks?days=${period}`} prefetch={false} aria-current={period === days ? 'page' : undefined} className={`rounded-xl border px-4 py-2 text-sm font-medium ${period === days ? 'border-neutral-900 bg-neutral-900 text-white' : 'bg-white text-neutral-700 hover:bg-neutral-50'}`}>
              {period} ngày
            </Link>
          ))}
        </nav>
      </header>

      <div className="overflow-hidden rounded-2xl border bg-white shadow-sm">
        {items.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead className="border-b bg-neutral-50 text-xs uppercase tracking-wide text-neutral-500">
                <tr>
                  <th className="px-4 py-3" scope="col">Hạng</th>
                  <th className="px-4 py-3" scope="col">Sản phẩm</th>
                  {CHANNELS.map(({ key, label }) => <th key={key} className="px-4 py-3 text-right" scope="col">{label}</th>)}
                </tr>
              </thead>
              <tbody className="divide-y">
                {items.map((item, index) => (
                  <tr key={item.product_id} className="hover:bg-neutral-50">
                    <td className="px-4 py-3 text-neutral-500">{index + 1}</td>
                    <td className="px-4 py-3">
                      {item.is_hidden
                        ? <span className="font-semibold text-neutral-900">{item.name} <span className="rounded-full bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800">Đang ẩn</span></span>
                        : <Link href={`/${locale}/product/${item.product_id}`} prefetch={false} className="font-semibold text-neutral-900 hover:underline">{item.name}</Link>}
                      <p className="mt-0.5 text-xs text-neutral-400">#{item.product_id} · {item.sku || 'Chưa có SKU'}</p>
                    </td>
                    {CHANNELS.map(({ key }) => <td key={key} className={`px-4 py-3 text-right tabular-nums ${key === 'total' ? 'font-semibold' : ''}`}>{number(item[key])}</td>)}
                  </tr>
                ))}
              </tbody>
              <tfoot className="border-t bg-neutral-50 font-semibold">
                <tr>
                  <th className="px-4 py-3" scope="row" colSpan={2}>Tất cả sản phẩm</th>
                  {CHANNELS.map(({ key }) => <td key={key} className="px-4 py-3 text-right tabular-nums">{number(sum(items, key))}</td>)}
                </tr>
              </tfoot>
            </table>
          </div>
        ) : (
          <p className="px-4 py-16 text-center text-neutral-500">Chưa có lượt bấm nào trong khoảng thời gian này.</p>
        )}
      </div>

      <p className="mt-4 text-sm leading-relaxed text-neutral-500">
        Đây là số lần khách bấm nút trên trang sản phẩm, không phải số khách hay số tin nhắn đã gửi. Sản phẩm trong Thùng rác không có trong bảng này nhưng vẫn giữ lượt bấm; khôi phục thì hiện lại, xóa vĩnh viễn thì mất.
      </p>
    </div>
  );
}
