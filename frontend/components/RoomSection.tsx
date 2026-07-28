import Link from "next/link";
import Image from "next/image";
import { ArrowRight } from "lucide-react";

const ROOM_CARDS = [
  {
    title: "Phòng Khách",
    slug: "living-room",
    desc: "Sofa sang trọng & Bàn trà hiện đại",
    image: "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?auto=format&fit=crop&w=800&q=80",
  },
  {
    title: "Phòng Ăn",
    slug: "dining-room",
    desc: "Bộ bàn ăn & Đèn thả lung linh",
    image: "https://images.unsplash.com/photo-1615066390971-03e4e1c36ddf?auto=format&fit=crop&w=800&q=80",
  },
  {
    title: "Phòng Ngủ",
    slug: "bedroom",
    desc: "Giường êm ái & Tủ quần áo cánh kính",
    image: "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=800&q=80",
  },
  {
    title: "Không Gian Làm Việc",
    slug: "office",
    desc: "Bàn đứng Ergonomic & Ghế xoay công thái học",
    image: "https://images.unsplash.com/photo-1518455027359-f3f8164ba6bd?auto=format&fit=crop&w=800&q=80",
  },
  {
    title: "Ngoài Trời",
    slug: "outdoor",
    desc: "Bàn ghế mây sân vườn & Ghế bập bênh",
    image: "https://images.unsplash.com/photo-1533090161767-e6ffed986c88?auto=format&fit=crop&w=800&q=80",
  },
];

export default function RoomSection() {
  return (
    <section className="py-16 bg-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div className="space-y-2">
            <span className="text-xs font-bold uppercase tracking-widest text-brand-600">
              Không Gian Sống
            </span>
            <h2 className="text-3xl sm:text-4xl font-light tracking-tight text-neutral-900">
              Cảm Cứu Cho Mọi <span className="font-semibold">Căn Phòng</span>
            </h2>
          </div>
          <p className="text-sm text-neutral-500 max-w-md font-light">
            Lựa chọn từng sản phẩm được thiết kế riêng biệt để hoàn thiện không gian sống của gia đình bạn.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-6">
          {ROOM_CARDS.map((room) => (
            <Link
              key={room.slug}
              href={`/products?room=${room.slug}`}
              className="group relative h-80 rounded-2xl overflow-hidden shadow-sm hover:shadow-xl transition-all duration-300 flex flex-col justify-end p-6"
            >
              <Image
                src={room.image}
                alt={room.title}
                fill
                sizes="(max-width: 768px) 100vw, (max-width: 1200px) 33vw, 20vw"
                className="object-cover object-center group-hover:scale-110 transition-transform duration-700"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-neutral-950/85 via-neutral-950/40 to-transparent" />

              <div className="relative z-10 space-y-1 text-white">
                <h3 className="text-lg font-semibold flex items-center justify-between">
                  <span>{room.title}</span>
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform text-brand-400" />
                </h3>
                <p className="text-xs text-neutral-300 font-light line-clamp-1">
                  {room.desc}
                </p>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}
