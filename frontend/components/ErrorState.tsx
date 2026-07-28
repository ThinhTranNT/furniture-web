import { AlertCircle, RefreshCw } from "lucide-react";

interface ErrorStateProps {
  onRetry?: () => void;
  message?: string;
}

export default function ErrorState({
  onRetry,
  message = "Đã xảy ra lỗi kết nối với máy chủ. Vui lòng kiểm tra lại dịch vụ backend."
}: ErrorStateProps) {
  return (
    <div className="bg-red-50/50 border border-red-200/80 rounded-2xl p-10 text-center max-w-lg mx-auto my-8 space-y-4">
      <div className="w-14 h-14 rounded-full bg-red-100 text-red-600 flex items-center justify-center mx-auto">
        <AlertCircle className="w-7 h-7" />
      </div>

      <div className="space-y-1.5">
        <h3 className="text-lg font-semibold text-red-900">Không thể kết nối</h3>
        <p className="text-sm text-red-700 font-light">{message}</p>
      </div>

      {onRetry && (
        <button
          onClick={onRetry}
          className="inline-flex items-center gap-2 px-5 py-2.5 bg-red-600 hover:bg-red-700 text-white text-sm font-medium rounded-xl shadow-sm transition-all"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Thử lại</span>
        </button>
      )}
    </div>
  );
}
