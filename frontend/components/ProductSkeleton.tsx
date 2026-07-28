export default function ProductSkeleton({ count = 8 }: { count?: number }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 sm:gap-8 animate-pulse">
      {Array.from({ length: count }).map((_, index) => (
        <div
          key={index}
          className="bg-white rounded-2xl border border-neutral-200/80 overflow-hidden flex flex-col h-[380px]"
        >
          <div className="w-full h-48 bg-neutral-200" />
          <div className="p-5 space-y-3 flex-1 flex flex-col justify-between">
            <div className="space-y-2">
              <div className="h-4 bg-neutral-200 rounded w-1/3" />
              <div className="h-5 bg-neutral-200 rounded w-3/4" />
              <div className="h-3 bg-neutral-200 rounded w-full" />
              <div className="h-3 bg-neutral-200 rounded w-2/3" />
            </div>
            <div className="pt-3 border-t border-neutral-100 flex items-center justify-between">
              <div className="h-6 bg-neutral-200 rounded w-24" />
              <div className="h-8 bg-neutral-200 rounded w-16" />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
