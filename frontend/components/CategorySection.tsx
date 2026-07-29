import Link from "next/link";
import Image from "next/image";
import { ArrowUpRight } from "lucide-react";

const MAIN_CATEGORY_CARDS = [
  {
    name: "Sofa",
    desc: "Sofa băng da bò & Sofa nỉ nhung",
    image: "https://images.unsplash.com/photo-1493663284031-b7e3aefcae8e?auto=format&fit=crop&w=800&q=80",
  },
  {
    name: "Giường",
    desc: "Giường gỗ sồi & Giường bọc nệm",
    image: "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=800&q=80",
  },
  {
    name: "Tủ",
    desc: "Tủ áo cánh kính & Tủ giày thông minh",
    image: "https://images.unsplash.com/photo-1595428774223-ef52624120d2?auto=format&fit=crop&w=800&q=80",
  },
  {
    name: "Bàn",
    desc: "Bàn ăn đá Ceramic & Bàn đứng nâng hạ",
    image: "https://images.unsplash.com/photo-1530018607912-eff2daa1bac4?auto=format&fit=crop&w=800&q=80",
  },
  {
    name: "Ghế",
    desc: "Ghế xoay Ergonomic & Ghế thư giãn",
    image: "https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=800&q=80",
  },
];

export default function CategorySection() {
  return (
    <section className="py-16 bg-neutral-100/60 border-t border-neutral-200/60">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
        <div className="text-center max-w-xl mx-auto space-y-2">
          <span className="text-xs font-bold uppercase tracking-widest text-brand-600">
            Danh Mục Chính
          </span>
          <h2 className="text-3xl sm:text-4xl font-light tracking-tight text-neutral-900">
            Tuyệt Tác Nội Thất Theo <span className="font-semibold">Chủng Loại</span>
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-6">
          {MAIN_CATEGORY_CARDS.map((cat) => (
            <Link
              key={cat.name}
              href={`/products?category=${encodeURIComponent(cat.name)}`}
              className="group bg-white rounded-2xl p-4 border border-neutral-200/80 shadow-sm hover:shadow-lg transition-all duration-300 flex flex-col space-y-4"
            >
              <div className="relative w-full aspect-square rounded-xl overflow-hidden bg-neutral-100">
                <Image
                  src={cat.image}
                  alt={cat.name}
                  fill
                  sizes="(max-width: 768px) 100vw, 20vw"
                  className="object-cover object-center group-hover:scale-105 transition-transform duration-500"
                />
              </div>

              <div className="flex items-center justify-between pt-1">
                <div>
                  <h3 className="font-semibold text-neutral-900 text-base group-hover:text-brand-600 transition-colors">
                    {cat.name}
                  </h3>
                  <p className="text-xs text-neutral-400 font-light line-clamp-1">
                    {cat.desc}
                  </p>
                </div>
                <div className="w-8 h-8 rounded-full bg-neutral-100 text-neutral-600 group-hover:bg-brand-600 group-hover:text-white flex items-center justify-center transition-colors">
                  <ArrowUpRight className="w-4 h-4" />
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}
