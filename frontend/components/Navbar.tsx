"use client";

import { useState, Suspense } from "react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { Menu, X, Sofa } from "lucide-react";

const NAV_LINKS = [
  { label: "Sản phẩm", href: "/products" },
  { label: "Phòng khách", href: "/products?room=living-room", room: "living-room" },
  { label: "Phòng Ăn", href: "/products?room=dining-room", room: "dining-room" },
  { label: "Phòng Ngủ", href: "/products?room=bedroom", room: "bedroom" },
  { label: "Không Gian Làm Việc", href: "/products?room=office", room: "office" },
  { label: "Ngoài Trời", href: "/products?room=outdoor", room: "outdoor" },
  { label: "Phụ kiện & trang trí", href: "/products?sub_category=accessories", subCategory: "accessories" },
];

function NavLinksContent() {
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const currentRoom = searchParams.get("room");
  const currentSubCategory = searchParams.get("sub_category");

  const isLinkActive = (link: typeof NAV_LINKS[0]) => {
    if (link.href === "/products" && pathname === "/products" && !currentRoom && !currentSubCategory) {
      return true;
    }
    if (link.room && currentRoom === link.room) {
      return true;
    }
    if (link.subCategory && currentSubCategory === link.subCategory) {
      return true;
    }
    return false;
  };

  return (
    <nav className="hidden lg:flex items-center gap-1 xl:gap-2">
      {NAV_LINKS.map((link) => {
        const active = isLinkActive(link);
        return (
          <Link
            key={link.href}
            href={link.href}
            className={`px-3.5 py-2 text-sm font-medium rounded-lg transition-all ${
              active
                ? "text-neutral-900 bg-neutral-100 font-semibold"
                : "text-neutral-600 hover:text-neutral-900 hover:bg-neutral-50"
            }`}
          >
            {link.label}
          </Link>
        );
      })}
    </nav>
  );
}

function MobileDrawerContent({ onSelect }: { onSelect: () => void }) {
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const currentRoom = searchParams.get("room");
  const currentSubCategory = searchParams.get("sub_category");

  const isLinkActive = (link: typeof NAV_LINKS[0]) => {
    if (link.href === "/products" && pathname === "/products" && !currentRoom && !currentSubCategory) {
      return true;
    }
    if (link.room && currentRoom === link.room) {
      return true;
    }
    if (link.subCategory && currentSubCategory === link.subCategory) {
      return true;
    }
    return false;
  };

  return (
    <div className="space-y-1">
      {NAV_LINKS.map((link) => {
        const active = isLinkActive(link);
        return (
          <Link
            key={link.href}
            href={link.href}
            onClick={onSelect}
            className={`block px-4 py-3 text-base font-medium rounded-lg transition-all ${
              active
                ? "text-neutral-900 bg-neutral-100 font-semibold"
                : "text-neutral-600 hover:text-neutral-900 hover:bg-neutral-50"
            }`}
          >
            {link.label}
          </Link>
        );
      })}
    </div>
  );
}

export default function Navbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 bg-white/90 backdrop-blur-md border-b border-neutral-200/80 transition-all">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-20">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-3 group">
            <div className="w-10 h-10 rounded-xl bg-neutral-900 text-white flex items-center justify-center shadow-md group-hover:bg-brand-600 transition-colors">
              <Sofa className="w-5 h-5" />
            </div>
            <div className="flex flex-col">
              <span className="font-semibold text-lg tracking-wider text-neutral-900 uppercase">
                LUXE HOME
              </span>
              <span className="text-[10px] text-neutral-500 tracking-widest uppercase -mt-1">
                Furniture Catalog
              </span>
            </div>
          </Link>

          {/* Desktop Navigation Menu wrapped in Suspense */}
          <Suspense fallback={
            <div className="hidden lg:flex items-center gap-2 text-sm text-neutral-400">
              Đang tải menu...
            </div>
          }>
            <NavLinksContent />
          </Suspense>

          {/* Mobile Menu Button */}
          <div className="flex lg:hidden">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-2.5 rounded-lg text-neutral-700 hover:text-neutral-900 hover:bg-neutral-100 transition-colors"
              aria-label="Toggle Navigation Menu"
            >
              {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Drawer Menu wrapped in Suspense */}
      {mobileMenuOpen && (
        <div className="lg:hidden bg-white border-b border-neutral-200 px-4 pt-2 pb-6 animate-fadeIn">
          <Suspense fallback={<div className="py-4 text-center text-sm text-neutral-400">Đang tải...</div>}>
            <MobileDrawerContent onSelect={() => setMobileMenuOpen(false)} />
          </Suspense>
        </div>
      )}
    </header>
  );
}
