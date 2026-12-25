import AdminTabs from './AdminTabs';

export default function AdminProductsLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <AdminTabs />
      {children}
    </>
  );
}
