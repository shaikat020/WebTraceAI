import {
  CheckCircle2,
  Clock,
  Globe,
  History,
  Plus,
  SearchCheck,
  Trash2,
  XCircle,
  AlertCircle,
} from "lucide-react";

function StatusDot({ status }) {
  if (status === "completed") {
    return <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />;
  }
  if (status === "failed") {
    return <XCircle className="h-4 w-4 shrink-0 text-rose-600" />;
  }
  return <Clock className="h-4 w-4 shrink-0 text-amber-500" />;
}

export default function Sidebar({
  health,
  healthError,
  history,
  activeTaskId,
  onNewResearch,
  onSelectTask,
  onDeleteTask,
}) {
  return (
    <aside className="flex w-full flex-col border-b border-slate-200 bg-white md:w-72 md:shrink-0 md:border-b-0 md:border-r">
      <div className="flex items-center gap-2.5 border-b border-slate-200 px-5 py-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-900 text-white">
          <SearchCheck className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-base font-semibold tracking-tight text-slate-900">WebTrace AI</h1>
          <p className="text-xs text-slate-500">Evidence-Verified Web Agent</p>
        </div>
      </div>

      <div className="p-4">
        <button
          type="button"
          onClick={onNewResearch}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-slate-800"
        >
          <Plus className="h-4 w-4" />
          New Research
        </button>
      </div>

      <div className="mx-4 mb-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
        {healthError ? (
          <div className="flex items-start gap-2 text-rose-700">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{healthError}</span>
          </div>
        ) : health ? (
          <div className="space-y-1 text-slate-600">
            <div className="flex items-center justify-between">
              <span className="font-medium text-slate-700">Backend</span>
              <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
                <Globe className="h-3.5 w-3.5" /> Connected
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="font-medium text-slate-700">Gemini API</span>
              <span
                className={`font-medium ${
                  health.gemini_configured ? "text-emerald-700" : "text-amber-700"
                }`}
              >
                {health.gemini_configured ? health.gemini_model : "Key Missing"}
              </span>
            </div>
          </div>
        ) : (
          <span className="text-slate-500">Checking backend status...</span>
        )}
      </div>

      <div className="flex items-center gap-1.5 px-4 pb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
        <History className="h-3.5 w-3.5" />
        Recent Research
      </div>

      <div className="flex-1 overflow-y-auto px-3 pb-4">
        {history.length === 0 ? (
          <p className="px-2 py-4 text-xs text-slate-400">
            No previous research tasks yet. Ask a question to begin.
          </p>
        ) : (
          <ul className="space-y-1">
            {history.map((task) => {
              const isSelected = task.task_id === activeTaskId;
              return (
                <li key={task.task_id} className="group relative flex items-center">
                  <button
                    type="button"
                    onClick={() => onSelectTask(task)}
                    className={`flex w-full items-start gap-2 rounded-lg py-2 pl-3 pr-8 text-left text-sm transition ${
                      isSelected
                        ? "bg-slate-100 font-medium text-slate-900"
                        : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                    }`}
                  >
                    <span className="mt-0.5">
                      <StatusDot status={task.status} />
                    </span>
                    <span className="line-clamp-2 flex-1 text-xs leading-relaxed">
                      {task.question}
                    </span>
                  </button>
                  {onDeleteTask && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteTask(task.task_id);
                      }}
                      title="Delete research item"
                      aria-label="Delete research item"
                      className="absolute right-1.5 rounded p-1 text-slate-400 opacity-0 transition hover:bg-rose-50 hover:text-rose-600 group-hover:opacity-100"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </aside>
  );
}
