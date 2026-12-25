'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import { readPercent } from '@/lib/bulk-selection.mjs';
import { BulkAction, BulkPreview, BulkRequest, Category } from '@/types/product';
import { applyBulk, previewBulk } from './actions';

export type BulkJob = {
  action: BulkAction;
  /** Which products: single ids or the current filter. */
  target: Pick<BulkRequest, 'ids' | 'filter'>;
  /** How many the owner believes were chosen. */
  expected: number;
};

const LOST = 'Không kết nối được tới máy chủ. Hãy kiểm tra mạng rồi thử lại.';
const number = (value: number) => value.toLocaleString('vi-VN');
const usd = (value: number | null) => (value === null ? '—' : `$${value.toLocaleString('en-US')}`);

const TEXT: Record<BulkAction, { title: string; verb: string; done: string; explain?: string }> = {
  hide: { title: 'Ẩn sản phẩm', verb: 'Ẩn', done: 'Đã ẩn', explain: 'Khách sẽ không còn thấy các sản phẩm này. Chúng vẫn ở trong danh sách quản trị và có thể hiện lại.' },
  show: { title: 'Hiện sản phẩm', verb: 'Hiện', done: 'Đã hiện', explain: 'Khách sẽ thấy lại các sản phẩm này.' },
  trash: { title: 'Chuyển vào Thùng rác', verb: 'Chuyển vào Thùng rác', done: 'Đã chuyển vào Thùng rác', explain: 'Khách sẽ không còn thấy các sản phẩm này. Có thể khôi phục trong mục Thùng rác.' },
  category: { title: 'Đổi danh mục', verb: 'Đổi danh mục', done: 'Đã đổi danh mục' },
  discount: { title: 'Giảm giá theo phần trăm', verb: 'Giảm giá', done: 'Đã giảm giá' },
  undo_discount: { title: 'Bỏ giảm giá', verb: 'Bỏ giảm giá', done: 'Đã bỏ giảm giá', explain: 'Giá bán trở về giá trước giảm, kể cả giá từng tùy chọn. Sản phẩm không có giá trước giảm thì giữ nguyên.' },
  restore: { title: 'Khôi phục sản phẩm', verb: 'Khôi phục', done: 'Đã khôi phục', explain: 'Sản phẩm trở lại danh sách và khách thấy lại, trừ sản phẩm đã ẩn từ trước.' },
  erase: { title: 'Xóa vĩnh viễn', verb: 'Xóa vĩnh viễn', done: 'Đã xóa vĩnh viễn' },
};

export default function BulkDialog({ job, categories = [], onClose, onApplied }: {
  job: BulkJob;
  categories?: Category[];
  onClose: () => void;
  onApplied: (message: string) => void;
}) {
  const { action, target, expected } = job;
  const text = TEXT[action];
  const asks = action === 'category' || action === 'discount';
  const erasing = action === 'erase';
  const dialog = useRef<HTMLDialogElement>(null);
  const summary = useRef<HTMLHeadingElement>(null);
  const [category, setCategory] = useState('');
  const [percent, setPercent] = useState('');
  const [confirmed, setConfirmed] = useState<{ request: BulkRequest; preview: BulkPreview } | null>(null);
  const [working, setWorking] = useState('');
  const [error, setError] = useState('');
  const [typed, setTyped] = useState('');

  const check = useCallback(async (request: BulkRequest) => {
    setConfirmed(null);
    setTyped('');
    setError('');
    setWorking('Đang kiểm tra, chưa ghi gì…');
    const result = await previewBulk(request).catch(() => ({ ok: false as const, error: LOST }));
    setWorking('');
    if (result.ok) setConfirmed({ request, preview: result.data });
    else setError(result.error);
  }, []);

  useEffect(() => {
    dialog.current?.showModal();
    if (!asks) check({ action, ...target });
    // The job never changes while the dialog is open.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    if (confirmed) summary.current?.focus();
  }, [confirmed]);

  function ask(event?: React.FormEvent) {
    event?.preventDefault();
    if (action === 'category') {
      if (!category) return setError('Hãy chọn danh mục.');
      return check({ action, ...target, category_id: category === 'none' ? null : Number(category) });
    }
    if (action === 'discount') {
      const value = readPercent(percent);
      if (value === null) return setError('Phần trăm giảm phải là số nguyên từ 1 đến 99.');
      return check({ action, ...target, percent: value });
    }
    check({ action, ...target });
  }

  async function apply() {
    if (!confirmed?.preview.fingerprint || working) return;
    const { request, preview } = confirmed;
    setError('');
    setWorking(`Đang ghi ${number(preview.count)} sản phẩm…`);
    const result = await applyBulk(request, preview.fingerprint!)
      .catch(() => ({ ok: false as const, error: 'Mất kết nối khi đang ghi nên chưa rõ kết quả. Hãy bấm “Kiểm tra lại”: nếu đã ghi xong thì sẽ không còn thay đổi nào.' }));
    setWorking('');
    if (result.ok) return onApplied(`${text.done} ${number(result.data.count)} sản phẩm.`);
    // Whatever happened, this confirmation has been used; a retry needs a fresh one.
    setConfirmed(null);
    setTyped('');
    setError(result.error);
  }

  const preview = confirmed?.preview;
  const ready = !!preview?.fingerprint && !working && (!erasing || typed.trim() === String(preview.count));
  const unchanged = preview ? preview.selected - preview.count : 0;
  return (
    <dialog
      ref={dialog}
      onCancel={(event) => { event.preventDefault(); if (!working) onClose(); }}
      onClose={onClose}
      className="m-0 h-full max-h-none w-full max-w-none overflow-y-auto bg-neutral-950/60 p-3 backdrop-blur-sm sm:p-4"
      aria-labelledby="bulk-title"
    >
      <div className="mx-auto my-4 max-w-2xl overflow-hidden rounded-2xl bg-neutral-50 text-sm shadow-2xl">
        <header className="flex items-center justify-between border-b bg-white px-5 py-4">
          <h2 id="bulk-title" className="text-xl font-bold">{text.title}</h2>
          <button type="button" onClick={onClose} disabled={!!working} className="rounded-full p-2 hover:bg-neutral-100 disabled:opacity-50" aria-label="Đóng"><X className="h-5 w-5" /></button>
        </header>

        <div className="grid gap-4 p-5">
          {asks && (
            <form onSubmit={ask} className="grid gap-3 rounded-2xl border bg-white p-4">
              {action === 'category' ? (
                <label className="grid gap-1.5 font-medium">Danh mục mới
                  <select className="w-full rounded-xl border px-3 py-2.5" value={category} disabled={!!working} onChange={(event) => { setCategory(event.target.value); setConfirmed(null); }}>
                    <option value="">Chọn danh mục</option>
                    {categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                    <option value="none">Không danh mục</option>
                  </select>
                </label>
              ) : (
                <>
                  <label className="grid gap-1.5 font-medium">Giảm bao nhiêu phần trăm?
                    <span className="flex items-center gap-2"><input className="w-28 rounded-xl border px-3 py-2.5" inputMode="numeric" autoComplete="off" placeholder="10" value={percent} disabled={!!working} onChange={(event) => { setPercent(event.target.value); setConfirmed(null); }} /> %</span>
                  </label>
                  <p className="text-neutral-600">Tính từ giá trước giảm nếu có, nếu không thì từ giá bán hiện tại; vì vậy giảm nhiều lần không bị cộng dồn. Giá mới làm tròn đến đô la gần nhất, đúng nửa đô la thì làm tròn lên. Giá từng tùy chọn cũng được giảm.</p>
                </>
              )}
              <div><button className="rounded-xl border bg-white px-4 py-2.5 font-medium hover:bg-neutral-50 disabled:opacity-50" disabled={!!working}>Xem trước</button></div>
            </form>
          )}

          <p role="status" className={working ? 'font-medium' : 'sr-only'}>{working}</p>
          {error && (
            <div role="alert" className="grid gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 font-medium text-red-700">
              <p>{error}</p>
              {!asks && <div><button type="button" className="rounded-xl border bg-white px-4 py-2 text-neutral-900" disabled={!!working} onClick={() => ask()}>Kiểm tra lại</button></div>}
            </div>
          )}

          {preview && (
            <section className="grid gap-3 rounded-2xl border bg-white p-4" aria-labelledby="bulk-summary">
              <h3 id="bulk-summary" ref={summary} tabIndex={-1} className="text-base font-semibold outline-none">
                {preview.count ? `Sẽ thay đổi ${number(preview.count)} sản phẩm (chưa ghi gì)` : 'Không có sản phẩm nào cần thay đổi'}
              </h3>
              {text.explain && !!preview.count && <p className="text-neutral-600">{text.explain}</p>}
              {preview.selected !== expected && <p className="rounded-xl bg-amber-50 px-3 py-2 text-amber-900">Danh sách đã thay đổi: lúc chọn là {number(expected)} sản phẩm, bây giờ là {number(preview.selected)}.</p>}
              {unchanged > 0 && <p className="text-neutral-600">{number(unchanged)} sản phẩm khác trong phần đã chọn giữ nguyên.</p>}
              {preview.notes.length > 0 && <ul className="list-disc rounded-xl bg-amber-50 py-2 pl-7 pr-3 text-amber-900">{preview.notes.map((note) => <li key={note}>{note}</li>)}</ul>}

              {preview.examples.length > 0 && (
                <div className="grid gap-2">
                  <p className="font-medium">Ví dụ giá cũ và giá mới</p>
                  <ul className="divide-y rounded-xl border">
                    {preview.examples.map((item) => (
                      <li key={item.id} className="grid gap-1 px-3 py-2">
                        <span className="font-medium [overflow-wrap:anywhere]">{item.name}</span>
                        {item.prices.map((price, index) => (
                          <span key={index} className="flex flex-wrap gap-x-2 text-neutral-600">
                            <span className="[overflow-wrap:anywhere]">{price.label}:</span>
                            <span className="tabular-nums"><del>{usd(price.old)}</del> → <strong className="text-neutral-900">{usd(price.new)}</strong></span>
                            <span className="tabular-nums">(giá trước giảm: {usd(price.original)})</span>
                          </span>
                        ))}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {preview.cleared_count > 0 && (
                <div className="grid gap-1 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-amber-900">
                  <p className="font-medium">{number(preview.cleared_count)} sản phẩm sẽ bị bỏ danh mục con vì không thuộc danh mục mới:</p>
                  <ul className="max-h-48 list-disc overflow-auto pl-5" tabIndex={0} aria-label="Sản phẩm bị bỏ danh mục con">
                    {preview.cleared.map((item) => <li key={item.id} className="[overflow-wrap:anywhere]">{item.name} (#{item.id}): bỏ “{item.sub_category}”</li>)}
                    {preview.cleared_count > preview.cleared.length && <li>và {number(preview.cleared_count - preview.cleared.length)} sản phẩm khác</li>}
                  </ul>
                </div>
              )}

              {preview.count > 0 && (
                <details open={erasing || preview.count <= 5}>
                  <summary className="cursor-pointer font-medium">Danh sách sản phẩm</summary>
                  <ul className="mt-2 max-h-48 list-disc overflow-auto pl-5 text-neutral-600" tabIndex={0} aria-label="Danh sách sản phẩm">
                    {preview.products.map((item) => <li key={item.id} className="[overflow-wrap:anywhere]">{item.name} (#{item.id}{item.sku ? ` · ${item.sku}` : ''})</li>)}
                    {preview.count > preview.products.length && <li>và {number(preview.count - preview.products.length)} sản phẩm khác</li>}
                  </ul>
                </details>
              )}

              {erasing && preview.count > 0 && (
                <div className="grid gap-3 rounded-xl border border-red-200 bg-red-50 p-4">
                  <p className="font-medium text-red-700">Sẽ xóa vĩnh viễn {number(preview.count)} sản phẩm cùng mọi nội dung và lượt bấm liên hệ. KHÔNG thể khôi phục.</p>
                  <label className="grid gap-1.5 font-medium">Gõ số {preview.count} để xác nhận
                    <input value={typed} onChange={(event) => setTyped(event.target.value)} inputMode="numeric" autoComplete="off" disabled={!!working} className="w-40 rounded-xl border border-neutral-300 bg-white px-3 py-2.5" />
                  </label>
                </div>
              )}
            </section>
          )}
        </div>

        <footer className="sticky bottom-0 flex flex-wrap items-center justify-end gap-3 border-t bg-white px-5 py-4">
          <button type="button" disabled={!!working} onClick={onClose} className="rounded-xl border px-4 py-2.5 font-medium disabled:opacity-50">{preview && !preview.count ? 'Đóng' : 'Hủy'}</button>
          {!!preview?.fingerprint && (
            <button type="button" disabled={!ready} onClick={apply} className={`rounded-xl px-5 py-2.5 font-semibold text-white disabled:opacity-50 ${erasing ? 'bg-red-600' : 'bg-neutral-900'}`}>
              {text.verb} ({number(preview.count)} sản phẩm)
            </button>
          )}
        </footer>
      </div>
    </dialog>
  );
}
