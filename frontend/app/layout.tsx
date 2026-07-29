import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Navbar from "@/components/Navbar";
import { LanguageProvider } from "@/context/LanguageContext";

const inter = Inter({
  subsets: ["latin", "vietnamese"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "LUXE HOME | Catalog Nội Thất Cao Cấp",
  description: "Website tra cứu catalog nội thất sang trọng: Sofa, Giường, Tủ, Bàn, Ghế, Đèn trang trí và Đồ trang trí không gian sống.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi" className={inter.variable}>
      <body className="min-h-screen flex flex-col bg-neutral-50 text-neutral-900 font-sans">
        <LanguageProvider>
          <Navbar />

          <main className="flex-1">{children}</main>

          <footer className="bg-neutral-900 text-neutral-400 text-xs border-t border-neutral-800 py-10 mt-16">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-center sm:text-left">
              <div>
                <p className="font-semibold text-white text-sm">LUXE HOME FURNITURE CATALOG</p>
                <p className="mt-1 font-light text-neutral-500">
                  Tra cứu & Khám phá phong cách thiết kế không gian sống hiện đại.
                </p>
              </div>
              <p className="font-light">
                © {new Date().getFullYear()} Luxe Home Catalog. All rights reserved.
              </p>
            </div>
          </footer>
        </LanguageProvider>
      </body>
    </html>
  );
}
