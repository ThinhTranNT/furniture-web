'use client';

import { useEffect, useRef, useState } from 'react';
import { ImagePlus, RotateCw, Upload } from 'lucide-react';
import { BatchProduct, countPhotos, groupByProduct, runBatch } from '@/lib/photo-batch.mjs';
import { checkPhotoFile, HEIC_HELP, MAX_BATCH_FILES, MAX_PRODUCT_PHOTOS, PHOTO_ACCEPT } from '@/lib/photo-files.mjs';
import { attachPhotos, matchPhotos } from '../photo-actions';
import { LOST, shrinkAndUpload } from '../upload-photo';

type Mode = 'add' | 'replace';
type Problem = { name: string; message: string };
type Plan = { products: BatchProduct[]; ambiguous: Problem[]; inTrash: Problem[]; unmatched: Problem[]; refused: Problem[]; notes: Problem[]; storageProblem: string };

const number = (value: number) => value.toLocaleString('vi-VN');
const buttonClass = 'inline-flex items-center justify-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold disabled:opacity-50';
const STATES = { waiting: 'Chờ tải', working: 'Đang tải…', uploaded: 'Đã tải, chưa gắn vào sản phẩm', saved: 'Đã lưu', failed: 'Lỗi' };

export default function BulkPhotos() {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [mode, setMode] = useState<Mode>('add');
  const [working, setWorking] = useState<'' | 'matching' | 'uploading'>('');
  const [started, setStarted] = useState(false);
  const [error, setError] = useState('');
  const [dragging, setDragging] = useState(false);
  // runBatch changes the plan in place; this redraws the page.
  const [, redraw] = useState(0);
  const gone = useRef(false);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    gone.current = false;
    const ignore = (event: DragEvent) => event.preventDefault();
    window.addEventListener('dragover', ignore);
    window.addEventListener('drop', ignore);
    return () => {
      gone.current = true;
      window.removeEventListener('dragover', ignore);
      window.removeEventListener('drop', ignore);
    };
  }, []);

  useEffect(() => {
    if (plan) heading.current?.focus();
  }, [plan]);

  // Leaving stops the upload: photos already saved stay saved, the rest would need choosing again.
  useEffect(() => {
    if (working !== 'uploading') return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    const ask = (event: MouseEvent) => {
      if ((event.target as Element).closest?.('a[href]') && !window.confirm('Đang tải ảnh. Rời trang sẽ dừng phần chưa tải. Vẫn rời trang?')) {
        event.preventDefault();
        event.stopPropagation();
      }
    };
    window.addEventListener('beforeunload', warn);
    document.addEventListener('click', ask, true);
    return () => {
      window.removeEventListener('beforeunload', warn);
      document.removeEventListener('click', ask, true);
    };
  }, [working]);

  async function choose(files: File[]) {
    if (!files.length || working) return;
    setPlan(null);
    setStarted(false);
    setError('');
    if (files.length > MAX_BATCH_FILES) return setError(`Đã chọn ${number(files.length)} file; tối đa ${MAX_BATCH_FILES} file mỗi lần. Hãy chia thành nhiều lần.`);
    const refused: Problem[] = [];
    const usable = files.filter((file) => {
      const message = checkPhotoFile(file);
      if (message) refused.push({ name: file.name, message });
      return !message;
    });
    const empty: Plan = { products: [], ambiguous: [], inTrash: [], unmatched: [], refused, notes: [], storageProblem: '' };
    if (!usable.length) return setPlan(empty);

    setWorking('matching');
    const result = await matchPhotos(usable.map((file) => file.name)).catch(() => ({ ok: false as const, error: LOST }));
    setWorking('');
    if (!result.ok) return setError(result.error);
    const { items, storage_problem } = result.data;
    const listed = (status: string) => items.flatMap((item, index) => (item.status === status ? [{ name: usable[index].name, message: item.message }] : []));
    setPlan({
      ...empty,
      products: groupByProduct(usable, items),
      ambiguous: listed('ambiguous'),
      inTrash: listed('in_trash'),
      unmatched: listed('unmatched'),
      notes: listed('matched').filter((item) => item.message),
      storageProblem: storage_problem,
    });
  }

  async function run(skipFailed = false) {
    if (!plan || working) return;
    setStarted(true);
    setError('');
    setWorking('uploading');
    try {
      setError(await runBatch(plan.products, {
        mode,
        skipFailed,
        upload: shrinkAndUpload,
        attach: (product, urls) => attachPhotos(product.id, product.sku, mode, urls).catch(() => ({ ok: false as const, error: LOST })),
        onChange: () => redraw((count) => count + 1),
        cancelled: () => gone.current,
      }));
    } finally {
      setWorking('');
    }
  }

  const products = plan?.products || [];
  const counts = countPhotos(products);
  const left = counts.total - counts.saved;
  const total = (product: BatchProduct) => product.photos.length + (mode === 'add' ? product.imageCount : 0);
  const tooMany = products.filter((product) => total(product) > MAX_PRODUCT_PHOTOS);
  // In replace mode these products still show their old photos, waiting for the failed ones.
  const held = products.filter((product) => product.photos.some((photo) => photo.state === 'uploaded') && product.photos.some((photo) => photo.state === 'failed'));
  const current = products.flatMap((product) => product.photos).find((photo) => photo.state === 'working');

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-6">
        <p className="text-sm font-semibold text-brand-600">Quản trị catalog</p>
        <h1 className="text-3xl font-bold tracking-tight">Tải ảnh hàng loạt</h1>
        <p className="mt-2 text-sm text-neutral-600">Đặt tên ảnh theo SKU, thêm số nếu có nhiều ảnh: <strong>SKU.jpg</strong>, <strong>SKU-1.jpg</strong>, <strong>SKU_2.png</strong>. Ảnh được xếp theo số đó. Bạn sẽ xem trước rồi mới tải.</p>
      </header>

      <section
        onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => { event.preventDefault(); setDragging(false); choose([...event.dataTransfer.files]); }}
        className={`grid gap-2 rounded-2xl border-2 border-dashed bg-white p-5 ${dragging ? 'border-neutral-900' : 'border-neutral-300'}`}
      >
        <label className="grid gap-3 text-sm font-medium">
          <span className="inline-flex items-center gap-2"><ImagePlus className="h-4 w-4" aria-hidden /> Chọn nhiều ảnh hoặc kéo thả vào đây (tối đa {MAX_BATCH_FILES} ảnh mỗi lần)</span>
          <input type="file" multiple accept={PHOTO_ACCEPT} disabled={!!working} onChange={(event) => { choose([...(event.target.files || [])]); event.target.value = ''; }} className="w-full min-w-0 text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-neutral-900 file:px-4 file:py-2 file:text-sm file:font-medium file:text-white" />
        </label>
        <p className="text-xs text-neutral-500">JPG, PNG hoặc WebP; ảnh lớn được tự thu nhỏ và xoay đúng chiều. {HEIC_HELP}</p>
      </section>

      <p role="status" className={working === 'matching' ? 'mt-4 text-sm font-medium' : 'sr-only'}>{working === 'matching' ? 'Đang tìm sản phẩm theo tên file…' : ''}</p>
      {error && <p role="alert" className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700 [overflow-wrap:anywhere]">{error}</p>}

      {plan && (
        <section className="mt-5 grid gap-5 rounded-2xl border bg-white p-5 text-sm shadow-sm" aria-labelledby="photo-plan">
          <h2 id="photo-plan" ref={heading} tabIndex={-1} className="font-semibold outline-none">{started ? 'Kết quả' : 'Xem trước (chưa tải gì)'}</h2>
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            {([['Khớp', counts.total], ['Không khớp', plan.unmatched.length], ['SKU ở Thùng rác', plan.inTrash.length], ['Không rõ sản phẩm', plan.ambiguous.length], ['File không dùng được', plan.refused.length]] as const).map(([label, value], index) => (
              <div key={label} className="rounded-xl bg-neutral-50 px-3 py-2"><dt className="text-xs text-neutral-500">{label}</dt><dd className={`text-xl font-bold ${index && value ? 'text-red-700' : ''}`}>{number(value)}</dd></div>
            ))}
          </dl>
          {plan.storageProblem && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 font-medium text-red-700">{plan.storageProblem}</p>}

          <Problems title="Không rõ thuộc sản phẩm nào, sẽ bỏ qua" items={plan.ambiguous} />
          <Problems title="SKU đang ở Thùng rác, sẽ bỏ qua" items={plan.inTrash} />
          <Problems title="Không khớp SKU nào, sẽ bỏ qua" items={plan.unmatched} />
          <Problems title="File không dùng được, sẽ bỏ qua" items={plan.refused} />
          <Problems title="Nên kiểm tra lại" items={plan.notes} />

          {products.length > 0 && (
            <>
              <fieldset className="grid gap-2 rounded-xl border p-4" disabled={started}>
                <legend className="px-1 font-medium">Với sản phẩm đã có ảnh</legend>
                <label className="flex items-start gap-2 py-1"><input type="radio" name="mode" className="mt-0.5" checked={mode === 'add'} onChange={() => setMode('add')} /> <span><strong>Thêm vào ảnh đang có</strong>: ảnh mới nằm sau, ảnh chính giữ nguyên.</span></label>
                <label className="flex items-start gap-2 py-1"><input type="radio" name="mode" className="mt-0.5" checked={mode === 'replace'} onChange={() => setMode('replace')} /> <span><strong>Thay ảnh đang có</strong>: bỏ các ảnh cũ khỏi sản phẩm, ảnh mới đầu tiên là ảnh chính. File ảnh cũ vẫn nằm trong kho ảnh.</span></label>
              </fieldset>
              {tooMany.length > 0 && !started && <p role="alert" className="font-medium text-red-700 [overflow-wrap:anywhere]">Mỗi sản phẩm tối đa {MAX_PRODUCT_PHOTOS} ảnh. Hãy bớt ảnh của: {tooMany.map((product) => `${product.sku} (${total(product)} ảnh)`).join(', ')}.</p>}

              {started && (
                <div className="grid gap-2">
                  <progress className="h-3 w-full" max={counts.total} value={counts.saved} aria-label="Số ảnh đã lưu" />
                  <p className="[overflow-wrap:anywhere]">Đã lưu <strong>{number(counts.saved)}/{number(counts.total)}</strong> ảnh{counts.failed > 0 && <>, <strong className="text-red-700">{number(counts.failed)} lỗi</strong></>}.{current && ` Đang tải ${current.file.name}…`}</p>
                  <p role="status" className="sr-only">{working ? 'Đang tải ảnh' : `Đã dừng. Đã lưu ${counts.saved} trong ${counts.total} ảnh, ${counts.failed} ảnh lỗi.`}</p>
                </div>
              )}
              {started && !working && held.length > 0 && (
                <div className="grid gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-amber-900">
                  <p>{number(held.length)} sản phẩm vẫn giữ ảnh cũ vì còn ảnh mới bị lỗi. Hãy thử lại, hoặc thay luôn bằng những ảnh đã tải được.</p>
                  <div><button type="button" onClick={() => run(true)} className={`${buttonClass} border border-amber-300 bg-white`}>Bỏ ảnh lỗi và thay ảnh cũ</button></div>
                </div>
              )}

              <div className="flex flex-wrap items-center gap-3">
                {left > 0 && (
                  <button type="button" disabled={!!working || !!plan.storageProblem || (!started && tooMany.length > 0)} onClick={() => run()} className={`${buttonClass} bg-neutral-900 text-white`}>
                    {started ? <RotateCw className="h-4 w-4" aria-hidden /> : <Upload className="h-4 w-4" aria-hidden />}
                    {working === 'uploading' ? 'Đang tải…' : started ? `Thử lại ${number(left)} ảnh chưa lưu` : `Tải ${number(counts.total)} ảnh cho ${number(products.length)} sản phẩm`}
                  </button>
                )}
                {started && !left && <p className="font-semibold text-emerald-700">Xong. Tất cả ảnh khớp đã được lưu.</p>}
              </div>

              <ul className="grid max-h-[32rem] gap-px overflow-auto rounded-xl border bg-neutral-200" tabIndex={0} aria-label="Ảnh theo sản phẩm">
                {products.map((product) => (
                  <li key={product.id} className="grid gap-1 bg-white px-4 py-3 [overflow-wrap:anywhere]">
                    <p className="font-medium">{product.sku} <span className="font-normal text-neutral-500">· {product.name}{!started && ` · đang có ${product.imageCount} ảnh`}</span></p>
                    <ol className="grid gap-1 text-neutral-600">
                      {product.photos.map((photo, index) => (
                        <li key={index} className="flex flex-wrap justify-between gap-x-4">
                          <span>{index + 1}. {photo.file.name}</span>
                          {started && <span className={photo.state === 'failed' ? 'font-medium text-red-700' : photo.state === 'saved' ? 'text-emerald-700' : ''}>{STATES[photo.state]}{photo.error && `: ${photo.error}`}</span>}
                        </li>
                      ))}
                    </ol>
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}
    </div>
  );
}

function Problems({ title, items }: { title: string; items: Problem[] }) {
  if (!items.length) return null;
  return (
    <div className="grid gap-1">
      <h3 className="font-medium">{title} ({number(items.length)})</h3>
      <ul className="max-h-48 overflow-auto rounded-xl border px-4 py-2" tabIndex={0} aria-label={title}>
        {items.map((item, index) => <li key={index} className="py-1 [overflow-wrap:anywhere]"><strong className="font-medium">{item.name}</strong>: {item.message}</li>)}
      </ul>
    </div>
  );
}
