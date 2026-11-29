import { AlertTriangle, CheckCircle2, Info, Loader2, XCircle } from "lucide-react";

function EventIcon({ status }) {
  if (status === "success") {
    return <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />;
  }
  if (status === "warning") {
    return <AlertTriangle className="h-4 w-4 shrink-0 text-amber-500" />;
  }
  if (status === "error") {
    return <XCircle className="h-4 w-4 shrink-0 text-rose-600" />;
  }
  return <Info className="h-4 w-4 shrink-0 text-slate-500" />;
}

export default function ProgressTracker({ task }) {
  if (!task) return null;

  const isRunning = task.status === "pending" || task.status === "running";

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          {isRunning ? (
            <Loader2 className="h-4 w-4 animate-spin text-slate-700" />
          ) : task.status === "completed" ? (
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          ) : (
            <XCircle className="h-4 w-4 text-rose-600" />
          )}
          <h2 className="text-sm font-semibold text-slate-900">Agent Activity & Progress</h2>
        </div>

        <span
          className={`rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${
            task.status === "completed"
              ? "bg-emerald-50 text-emerald-700"
              : task.status === "failed"
              ? "bg-rose-50 text-rose-700"
              : "bg-amber-50 text-amber-700"
          }`}
        >
          {task.status}
        </span>
      </div>

      {task.error && (
        <div className="mb-3 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
          {task.error}
        </div>
      )}

      <ul className="max-h-60 space-y-2 overflow-y-auto pr-1 text-xs">
        {task.progress.map((item, idx) => (
          <li
            key={`${item.timestamp}-${idx}`}
            className="flex items-start gap-2 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2"
          >
            <span className="mt-0.5">
              <EventIcon status={item.status} />
            </span>
            <div className="flex-1">
              <span className="mr-2 rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-700">
                {item.step}
              </span>
              <span className="text-slate-700">{item.message}</span>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
