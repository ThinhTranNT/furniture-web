import ProductSkeleton from "@/components/ProductSkeleton";

export default function Loading() {
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="h-10 bg-neutral-200 rounded w-1/4 animate-pulse" />
      <div className="h-32 bg-neutral-200 rounded-2xl animate-pulse" />
      <ProductSkeleton count={12} />
    </div>
  );
}
