'use client';

import { useEffect, useRef, useState } from 'react';
import { Download, FileSpreadsheet, Trash2, Upload, X } from 'lucide-react';
import { checkExcelFile, MAX_EXCEL_BYTES, MAX_EXCEL_ROWS } from '@/lib/excel-upload.mjs';
import { ExcelAction, ExcelPreview } from '@/types/product';
import { applyExcel, DataResult, downloadExcel, exportBeforeDelete, previewExcel, restoreProducts } from './actions';

const XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
const LOST = 'Không kết nối được tới máy chủ. Hãy kiểm tra mạng rồi thử lại.';
const buttonClass = 'inline-flex items-center justify-center gap-2 rounded-xl border bg-white px-4 py-2.5 text-sm font-medium hover:bg-neutral-50 disabled:opacity-50';
const number = (value: number) => value.toLocaleString('vi-VN');

async function attempt<T>(action: () => Promise<DataResult<T>>, lost = LOST): Promise<DataResult<T>> {
  try {
    return await action();
  } catch {
    return { ok: false, error: lost };
  }
}

function saveFile(bytes: Uint8Array, name: string) {
  const url = URL.createObjectURL(new Blob([new Uint8Array(bytes)], { type: XLSX }));
  const link = document.createElement('a');
  link.href = url;
  link.download = `${name}-${new Date().toLocaleDateString('sv-SE')}.xlsx`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export default function ExcelTools({ disabled, onApplied }: { disabled: boolean; onApplied: (message: string) => void }) {
  const [open, setOpen] = useState<ExcelAction | null>(null);
  const [status, setStatus] = useState('');
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');
  const opener = useRef<HTMLButtonElement | null>(null);

  function openDialog(event: React.MouseEvent<HTMLButtonElement>, action: ExcelAction) {
    opener.current = event.currentTarget;
    setOpen(action);
  }

  function closeDialog() {
    setOpen(null);
    // Removing the dialog drops keyboard focus; give it back to the button that opened it.
    requestAnimationFrame(() => opener.current?.focus());
  }

  async function download(kind: 'template' | 'export') {
    setError('');
    setStatus(kind === 'template' ? 'Đang tạo file mẫu…' : 'Đang xuất tất cả sản phẩm…');
    setDownloading(true);
    const result = await attempt(() => downloadExcel(kind));
    setDownloading(false);
    setStatus('');
    if (!result.ok) return setError(result.error);
    saveFile(result.data, kind === 'template' ? 'mau-san-pham' : 'san-pham');
    if (result.data.length > MAX_EXCEL_BYTES) {
      setStatus('Đã xuất. File này lớn hơn 1,8 MB: trước khi nhập lại, hãy xóa bớt dòng hoặc cột không sửa. Phần đã xóa khỏi file vẫn giữ nguyên trên website.');
    }
  }

  const locked = disabled || downloading;
  return (
    <section className="mb-5 rounded-2xl border bg-white p-4 shadow-sm" aria-labelledby="excel-title">
      <div className="flex flex-wrap items-center gap-2">
        <h2 id="excel-title" className="mr-auto inline-flex items-center gap-2 text-sm font-semibold"><FileSpreadsheet className="h-4 w-4" aria-hidden /> Làm nhiều sản phẩm bằng Excel</h2>
        <button type="button" className={buttonClass} disabled={locked} onClick={() => download('template')}><Download className="h-4 w-4" aria-hidden /> Tải file mẫu</button>
        <button type="button" className={buttonClass} disabled={locked} onClick={() => download('export')}><Download className="h-4 w-4" aria-hidden /> Xuất Excel</button>
        <button type="button" className={buttonClass} disabled={locked} onClick={(event) => openDialog(event, 'import')}><Upload className="h-4 w-4" aria-hidden /> Nhập Excel</button>
        <button type="button" className={`${buttonClass} border-red-200 text-red-600 hover:bg-red-50`} disabled={locked} onClick={(event) => openDialog(event, 'delete')}><Trash2 className="h-4 w-4" aria-hidden /> Xóa bằng Excel</button>
      </div>
      <p role="status" className={status ? 'mt-3 text-sm text-neutral-600' : 'sr-only'}>{status}</p>
      {error && <p role="alert" className="mt-3 text-sm font-medium text-red-700">{error}</p>}
      {open && <ExcelDialog action={open} onClose={closeDialog} onApplied={(message) => { closeDialog(); onApplied(message); }} />}
    </section>
  );
}

function ExcelDialog({ action, onClose, onApplied }: { action: ExcelAction; onClose: () => void; onApplied: (message: string) => void }) {
  const deleting = action === 'delete';
  const dialog = useRef<HTMLDialogElement>(null);
  const summary = useRef<HTMLHeadingElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ExcelPreview | null>(null);
  const [working, setWorking] = useState('');
  const [error, setError] = useState('');
  const [typed, setTyped] = useState('');

  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  useEffect(() => {
    if (preview) summary.current?.focus();
  }, [preview]);

  const form = (upload: File) => {
    const data = new FormData();
    data.set('file', upload);
    return data;
  };

  async function choose(picked: File | undefined) {
    setPreview(null);
    setFile(null);
    setTyped('');
    const problem = picked ? checkExcelFile(picked) : '';
    setError(problem);
    if (!picked || problem) return;
    try {
      // Keep a copy, so editing the file on disk after the preview cannot change what is sent.
      setFile(new File([await picked.arrayBuffer()], picked.name));
    } catch {
      setError('Không đọc được file. Hãy đóng file trong Excel rồi chọn lại.');
    }
  }

  async function run<T>(label: string, task: () => Promise<DataResult<T>>, lost?: string) {
    setError('');
    setWorking(label);
    const result = await attempt(task, lost);
    setWorking('');
    if (!result.ok) setError(result.error);
    return result.ok ? result.data : null;
  }

  async function check() {
    if (!file) return setError('Chưa chọn file Excel.');
    setPreview(null);
    setTyped('');
    const result = await run('Đang kiểm tra file, chưa ghi gì…', () => previewExcel(action, form(file)));
    if (result) setPreview(result);
  }

  async function backup() {
    if (!file) return;
    const bytes = await run('Đang xuất các sản phẩm sắp xóa…', () => exportBeforeDelete(form(file)));
    if (bytes) saveFile(bytes, 'san-pham-sap-xoa');
  }

  async function restoreFromTrash() {
    if (!preview) return;
    const restored = await run('Đang khôi phục từ Thùng rác…', () => restoreProducts(preview.in_trash.map((item) => item.id)));
    if (restored) await check();
  }

  async function confirm() {
    if (!file || !preview?.fingerprint || working) return;
    const { fingerprint } = preview;
    const result = await run(
      deleting ? `Đang chuyển ${number(preview.counts.delete)} sản phẩm vào Thùng rác…` : `Đang ghi ${number(preview.counts.add + preview.counts.update)} sản phẩm…`,
      () => applyExcel(action, form(file), fingerprint),
      'Mất kết nối khi đang ghi nên chưa rõ kết quả. Hãy bấm “Xem trước” lại: nếu đã ghi xong thì sẽ không còn thay đổi nào.',
    );
    // Whatever happened, this preview has been used; a retry needs a fresh one.
    if (!result) return setPreview(null);
    onApplied(deleting
      ? `Đã chuyển ${number(result.delete)} sản phẩm vào Thùng rác.`
      : `Đã nhập Excel: thêm ${number(result.add)}, cập nhật ${number(result.update)}, không đổi ${number(result.same)} sản phẩm.`);
  }

  function cancel(event: React.SyntheticEvent) {
    // Closing the file picker also sends "cancel" up here; only Escape on the dialog should close it.
    if (event.target !== event.currentTarget) return;
    event.preventDefault();
    if (!working) onClose();
  }

  const counts = preview?.counts;
  const ready = !!preview?.fingerprint && !working && (!deleting || typed.trim() === String(counts?.delete));
  const badge = { add: 'Thêm', update: 'Sửa', delete: 'Thùng rác' };
  return (
    <dialog ref={dialog} onCancel={cancel} onClose={onClose} className="m-0 h-full max-h-none w-full max-w-none overflow-y-auto bg-neutral-950/60 p-4 backdrop-blur-sm" aria-labelledby="excel-dialog-title">
      <div className="mx-auto my-4 max-w-4xl overflow-hidden rounded-2xl bg-neutral-50 shadow-2xl">
        <header className="flex items-center justify-between border-b bg-white px-6 py-4">
          <h2 id="excel-dialog-title" className="text-xl font-bold">{deleting ? 'Xóa bằng Excel' : 'Nhập Excel'}</h2>
          <button type="button" onClick={onClose} disabled={!!working} className="rounded-full p-2 hover:bg-neutral-100 disabled:opacity-50" aria-label="Đóng"><X className="h-5 w-5" /></button>
        </header>

        <div className="grid gap-5 p-6">
          <form className="grid gap-3 rounded-2xl border bg-white p-5" onSubmit={(event) => { event.preventDefault(); check(); }}>
            <p className="text-sm text-neutral-600">
              {deleting
                ? 'Chọn file có cột ID hoặc SKU của các sản phẩm muốn xóa. Chỉ những sản phẩm có trong file bị chuyển vào Thùng rác, và có thể khôi phục.'
                : 'Dòng có ID hoặc SKU đã có sẽ được cập nhật, còn lại là thêm mới. Ô trống giữ nguyên giá trị cũ. Sản phẩm không có trong file không bị xóa. Giá từng tùy chọn không thay đổi.'}
              {` Tối đa ${number(MAX_EXCEL_ROWS)} dòng và 1,8 MB mỗi file.`}
            </p>
            <label className="grid gap-1.5 text-sm font-medium">File Excel (.xlsx)
              <input type="file" accept=".xlsx" disabled={!!working} onChange={(event) => choose(event.target.files?.[0])} className="w-full rounded-xl border border-neutral-300 bg-white px-3 py-2.5 text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-neutral-100 file:px-3 file:py-1.5 file:text-sm file:font-medium" />
            </label>
            <div><button className="rounded-xl bg-neutral-900 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50" disabled={!file || !!working}>Xem trước</button></div>
          </form>

          <div role="status">
            {working && <div className="grid gap-2 text-sm font-medium"><span>{working}</span><progress className="h-2 w-full" aria-label={working} /></div>}
          </div>
          {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700 [overflow-wrap:anywhere]">{error}</p>}

          {preview && counts && (
            <section className="grid gap-4 rounded-2xl border bg-white p-5 text-sm" aria-labelledby="excel-summary">
              <h3 id="excel-summary" ref={summary} tabIndex={-1} className="font-semibold outline-none">Xem trước (chưa ghi gì)</h3>
              <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {(deleting
                  ? [['Vào Thùng rác', counts.delete], ['Không tìm thấy', counts.not_found], ['Lỗi', counts.errors]] as const
                  : [['Sẽ thêm', counts.add], ['Sẽ sửa', counts.update], ['Không đổi', counts.same], ['Không tìm thấy', counts.not_found], ['Lỗi', counts.errors]] as const
                ).map(([label, value]) => <div key={label} className="rounded-xl bg-neutral-50 px-3 py-2"><dt className="text-xs text-neutral-500">{label}</dt><dd className={`text-xl font-bold ${label === 'Lỗi' && value ? 'text-red-700' : ''}`}>{number(value)}</dd></div>)}
              </dl>
              {preview.example_rows.length > 0 && <p className="text-neutral-600">Đã bỏ qua dòng ví dụ (dòng {preview.example_rows.join(', ')}).</p>}

              {preview.errors.length > 0 && (
                <div className="grid gap-2">
                  <p className="font-medium text-red-700">File có lỗi nên chưa thể ghi. Hãy sửa file rồi chọn lại.</p>
                  <div className="max-h-72 overflow-auto rounded-xl border" tabIndex={0} role="region" aria-label="Danh sách lỗi">
                    <table className="w-full min-w-[560px] text-left"><thead className="bg-neutral-50 text-xs text-neutral-500"><tr><th scope="col" className="px-3 py-2">Dòng</th><th scope="col" className="px-3 py-2">Cột</th><th scope="col" className="px-3 py-2">Lỗi</th></tr></thead>
                      <tbody className="divide-y">{preview.errors.map((item, index) => <tr key={index}><td className="px-3 py-2">{item.row}</td><td className="px-3 py-2">{item.column || '—'}</td><td className="px-3 py-2 [overflow-wrap:anywhere]">{item.message}</td></tr>)}</tbody>
                    </table>
                  </div>
                  {counts.errors > preview.errors.length && <p className="text-neutral-500">Còn {number(counts.errors - preview.errors.length)} lỗi khác.</p>}
                </div>
              )}

              {preview.in_trash.length > 0 && (
                <div className="grid gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-amber-900">
                  <p className="font-medium">{number(preview.in_trash.length)} sản phẩm trong file đang ở Thùng rác</p>
                  <p className="[overflow-wrap:anywhere]">{preview.in_trash.slice(0, 20).map((item) => `${item.name} (#${item.id})`).join('; ')}{preview.in_trash.length > 20 && '…'}. Khôi phục thì các sản phẩm này trở lại danh sách, và file được kiểm tra lại.</p>
                  <div><button type="button" className={buttonClass} disabled={!!working} onClick={restoreFromTrash}>Khôi phục và xem trước lại</button></div>
                </div>
              )}
              {preview.warnings.length > 0 && <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-amber-900"><p className="font-medium">Lưu ý</p><ul className="mt-1 max-h-40 list-disc overflow-auto pl-5" tabIndex={0} aria-label="Danh sách lưu ý">{preview.warnings.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}
              {deleting && preview.not_found.length > 0 && <p className="text-neutral-600 [overflow-wrap:anywhere]">Không tìm thấy, sẽ bỏ qua: {preview.not_found.slice(0, 20).map((item) => `dòng ${item.row} (${item.key} ${item.value})`).join('; ')}{counts.not_found > 20 ? `; và ${number(counts.not_found - 20)} dòng khác` : ''}.</p>}

              {preview.items.length > 0 && (
                <div className="grid gap-2">
                  <div className="max-h-96 overflow-auto rounded-xl border" tabIndex={0} role="region" aria-label="Danh sách sản phẩm sẽ thay đổi">
                    <table className="w-full min-w-[640px] text-left"><thead className="bg-neutral-50 text-xs text-neutral-500"><tr><th scope="col" className="px-3 py-2">Dòng</th><th scope="col" className="px-3 py-2">Việc</th><th scope="col" className="px-3 py-2">Sản phẩm</th>{!deleting && <th scope="col" className="px-3 py-2">Thay đổi</th>}</tr></thead>
                      <tbody className="divide-y">{preview.items.map((item) => (
                        <tr key={item.row} className="align-top">
                          <td className="px-3 py-2">{item.row}</td>
                          <td className="px-3 py-2 font-medium">{badge[item.action]}</td>
                          <td className="px-3 py-2 [overflow-wrap:anywhere]">{item.name}<span className="block text-xs text-neutral-500">{item.id ? `#${item.id} · ` : ''}{item.sku || 'Chưa có SKU'}</span></td>
                          {!deleting && <td className="px-3 py-2 [overflow-wrap:anywhere]">{item.changes.map((change) => <p key={change.field}><span className="font-medium">{change.field}:</span> <del className="text-neutral-500">{change.old}</del> → {change.new}</p>)}</td>}
                        </tr>
                      ))}</tbody>
                    </table>
                  </div>
                  {counts.add + counts.update + counts.delete > preview.items.length && <p className="text-neutral-500">Chỉ hiện {number(preview.items.length)} dòng đầu; các số ở trên đã tính đủ.</p>}
                </div>
              )}

              {!preview.fingerprint && !counts.errors && <p className="font-medium">Không có gì để {deleting ? 'xóa' : 'ghi'}.</p>}
              {deleting && preview.fingerprint && (
                <div className="grid gap-3 rounded-xl border border-red-200 bg-red-50 p-4">
                  <p className="font-medium text-red-700">Sẽ chuyển {number(counts.delete)} sản phẩm vào Thùng rác, trong tổng số {number(preview.total_products)}. Khách sẽ không còn thấy; có thể khôi phục trong mục Thùng rác.{counts.delete === preview.total_products && ' Đây là TOÀN BỘ sản phẩm của website!'}</p>
                  <div><button type="button" className={buttonClass} disabled={!!working} onClick={backup}><Download className="h-4 w-4" aria-hidden /> Xuất Excel các sản phẩm sắp xóa</button></div>
                  <label className="grid gap-1.5 font-medium">Gõ số {counts.delete} để xác nhận
                    <input value={typed} onChange={(event) => setTyped(event.target.value)} inputMode="numeric" autoComplete="off" disabled={!!working} className="w-40 rounded-xl border border-neutral-300 bg-white px-3 py-2.5" />
                  </label>
                </div>
              )}
            </section>
          )}
        </div>

        <footer className="sticky bottom-0 flex flex-wrap items-center justify-end gap-3 border-t bg-white px-6 py-4">
          <button type="button" disabled={!!working} onClick={onClose} className="rounded-xl border px-4 py-2.5 text-sm font-medium disabled:opacity-50">Đóng</button>
          {preview?.fingerprint && counts && (
            <button type="button" disabled={!ready} onClick={confirm} className={`rounded-xl px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50 ${deleting ? 'bg-red-600' : 'bg-neutral-900'}`}>
              {deleting ? `Chuyển ${number(counts.delete)} vào Thùng rác` : `Ghi ${number(counts.add + counts.update)} sản phẩm`}
            </button>
          )}
        </footer>
      </div>
    </dialog>
  );
}
