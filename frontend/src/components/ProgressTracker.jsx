import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Info,
  Loader2,
  XCircle,
} from "lucide-react";

const PIPELINE_STAGES = [
  { key: "planning", label: "Plan" },
  { key: "search", label: "Discover" },
  { key: "browsing", label: "Browse" },
  { key: "verifying", label: "Verify" },
  { key: "analyzing", label: "Analyze" },
  { key: "answering", label: "Answer" },
];

function getStageIndex(progress) {
  let maxIdx = 0;
  for (const item of progress) {
    const step = item.step;
    if (step === "completed") return PIPELINE_STAGES.length;
    if (step === "answering") maxIdx = Math.max(maxIdx, 5);
    else if (step === "analyzing") maxIdx = Math.max(maxIdx, 4);
    else if (step === "extracting" || step === "verifying") maxIdx = Math.max(maxIdx, 3);
    else if (step === "browsing") maxIdx = Math.max(maxIdx, 2);
    else if (step === "search" || step === "urls") maxIdx = Math.max(maxIdx, 1);
    else if (step === "planning") maxIdx = Math.max(maxIdx, 0);
  }
  return maxIdx;
}

function EventIcon({ status }) {
  if (status === "success") {
    return <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />;
  }
  if (status === "warning") {
    return <AlertTriangle className="h-4 w-4 shrink-0 text-amber-500 dark:text-amber-400" />;
  }
  if (status === "error") {
    return <XCircle className="h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" />;
  }
  return <Info className="h-4 w-4 shrink-0 text-slate-500 dark:text-slate-400" />;
}

export default function ProgressTracker({ task }) {
  const isCompleted = task?.status === "completed";
  const [showLogs, setShowLogs] = useState(!isCompleted);

  useEffect(() => {
    setShowLogs(task?.status !== "completed");
  }, [task?.task_id, task?.status]);

  if (!task) return null;

  const progressItems = task.progress || [];
  const isRunning = task.status === "pending" || task.status === "running";
  const activeStageIdx = getStageIndex(progressItems);

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          {isRunning ? (
            <Loader2 className="h-4 w-4 animate-spin text-indigo-600 dark:text-indigo-400" />
          ) : isCompleted ? (
            <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
          ) : (
            <XCircle className="h-4 w-4 text-rose-600 dark:text-rose-400" />
          )}
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
            Research Progress
          </h2>
        </div>

        <div className="flex items-center gap-2">
          <span
            className={`rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${
              isCompleted
                ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                : task.status === "failed"
                ? "bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300"
                : "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
            }`}
          >
            {task.status}
          </span>

          <button
            type="button"
            onClick={() => setShowLogs((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
          >
            {showLogs ? (
              <>
                Hide log <ChevronUp className="h-3.5 w-3.5" />
              </>
            ) : (
              <>
                Show log ({progressItems.length}) <ChevronDown className="h-3.5 w-3.5" />
              </>
            )}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
        {PIPELINE_STAGES.map((stage, idx) => {
          const done = isCompleted || idx < activeStageIdx;
          const current = isRunning && idx === activeStageIdx;
          return (
            <div key={stage.key} className="space-y-1.5">
              <div
                className={`h-1.5 w-full rounded-full transition-colors ${
                  done
                    ? "bg-emerald-500 dark:bg-emerald-400"
                    : current
                    ? "bg-indigo-500 dark:bg-indigo-400"
                    : "bg-slate-200 dark:bg-slate-800"
                }`}
              />
              <div className="flex items-center justify-center gap-1 text-[11px] font-medium">
                <span
                  className={
                    done
                      ? "text-emerald-700 dark:text-emerald-400"
                      : current
                      ? "text-indigo-700 dark:text-indigo-300"
                      : "text-slate-400 dark:text-slate-500"
                  }
                >
                  {stage.label}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {task.error && (
        <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
          {task.error}
        </div>
      )}

      {showLogs && (
        <ul className="mt-4 max-h-60 space-y-2 overflow-y-auto pr-1 text-xs">
          {progressItems.map((item, idx) => (
            <li
              key={`${item.timestamp}-${idx}`}
              className="flex items-start gap-2 rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 dark:border-slate-800 dark:bg-slate-950/60"
            >
              <span className="mt-0.5">
                <EventIcon status={item.status} />
              </span>
              <div className="flex-1">
                <span className="mr-2 rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  {item.step}
                </span>
                <span className="text-slate-700 dark:text-slate-300">{item.message}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
