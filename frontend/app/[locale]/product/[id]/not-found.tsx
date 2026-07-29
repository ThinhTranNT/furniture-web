import Link from "next/link";
import { PackageX, ArrowLeft } from "lucide-react";
import { getTranslations, getLocale } from "next-intl/server";

export default async function NotFound() {
  const locale = await getLocale();
  const tEmpty = await getTranslations("empty");
  const tProduct = await getTranslations("product");

  return (
    <div className="min-h-[60vh] max-w-7xl mx-auto px-4 flex items-center justify-center py-16">
      <div className="bg-white border border-neutral-200 rounded-3xl p-12 text-center max-w-md w-full shadow-sm space-y-6">
        <div className="w-20 h-20 rounded-full bg-neutral-100 text-neutral-400 flex items-center justify-center mx-auto">
          <PackageX className="w-10 h-10" />
        </div>

        <div className="space-y-2">
          <h2 className="text-2xl font-semibold text-neutral-900">{tEmpty("title")}</h2>
          <p className="text-sm text-neutral-500 font-light">
            {tEmpty("subtitle")}
          </p>
        </div>

        <Link
          href={`/${locale}/products`}
          className="inline-flex items-center justify-center gap-2 w-full py-3 bg-neutral-900 hover:bg-neutral-800 text-white text-sm font-medium rounded-xl transition-all shadow-sm"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>{tProduct("back_to_list")}</span>
        </Link>
      </div>
    </div>
  );
}
