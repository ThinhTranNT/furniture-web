'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useLocale } from 'next-intl';

export default function AdminTabs() {
  const pathname = usePathname();
  const products = `/${useLocale()}/admin/products`;
  const tabs = [
    { href: products, label: 'Sản phẩm' },
    { href: `${products}/photos`, label: 'Tải ảnh hàng loạt' },
    { href: `${products}/trash`, label: 'Thùng rác' },
    { href: `${products}/contact-clicks`, label: 'Lượt bấm liên hệ' },
  ];

  return (
    <nav aria-label="Quản trị" className="mx-auto flex max-w-7xl flex-wrap gap-2 px-4 pt-6 sm:px-6 lg:px-8">
      {tabs.map(({ href, label }) => {
        const current = pathname === href;
        return (
          <Link key={href} href={href} prefetch={false} aria-current={current ? 'page' : undefined} className={`rounded-xl border px-4 py-2 text-sm font-medium ${current ? 'border-neutral-900 bg-neutral-900 text-white' : 'bg-white text-neutral-700 hover:bg-neutral-50'}`}>
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
