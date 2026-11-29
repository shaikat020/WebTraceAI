import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Globe,
  History,
  Moon,
  Plus,
  SearchCheck,
  Sun,
  Trash2,
  X,
  XCircle,
} from "lucide-react";

function StatusDot({ status }) {
  if (status === "completed") {
    return <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />;
  }
  if (status === "failed") {
    return <XCircle className="h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" />;
  }
  return <Clock className="h-4 w-4 shrink-0 text-amber-500 dark:text-amber-400" />;
}

export default function Sidebar({
  theme,
  onToggleTheme,
  health,
  healthError,
  history,
  activeTaskId,
  onNewResearch,
  onSelectTask,
  onDeleteTask,
  onCloseMobile,
}) {
  return (
    <aside className="flex h-full w-72 shrink-0 flex-col border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-4 dark:border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
            <SearchCheck className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-slate-900 dark:text-white">
              WebTrace AI
            </h1>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Evidence-Verified Agent
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={onToggleTheme}
            title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            className="rounded-lg border border-slate-200 bg-slate-50 p-2 text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 dark:hover:text-white"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {onCloseMobile && (
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close sidebar"
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800 md:hidden"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      <div className="p-3.5">
        <button
          type="button"
          onClick={() => {
            onNewResearch();
            if (onCloseMobile) onCloseMobile();
          }}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-700 dark:bg-indigo-500 dark:hover:bg-indigo-600"
        >
          <Plus className="h-4 w-4" />
          New Research
        </button>
      </div>

      <div className="mx-3.5 mb-3 rounded-xl border border-slate-200 bg-slate-50/80 p-3 text-xs dark:border-slate-800 dark:bg-slate-950/60">
        {healthError ? (
          <div className="flex items-start gap-2 text-rose-700 dark:text-rose-400">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{healthError}</span>
          </div>
        ) : health ? (
          <div className="space-y-1.5 text-slate-600 dark:text-slate-300">
            <div className="flex items-center justify-between">
              <span className="font-medium text-slate-700 dark:text-slate-300">Backend</span>
              <span className="inline-flex items-center gap-1 font-medium text-emerald-700 dark:text-emerald-400">
                <Globe className="h-3.5 w-3.5" /> Connected
              </span>
            </div>
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium text-slate-700 dark:text-slate-300">Gemini</span>
              <span
                className={`truncate font-medium ${
                  health.gemini_configured
                    ? "text-emerald-700 dark:text-emerald-400"
                    : "text-amber-700 dark:text-amber-400"
                }`}
                title={health.gemini_model}
              >
                {health.gemini_configured ? health.gemini_model : "Key Missing"}
              </span>
            </div>
          </div>
        ) : (
          <span className="text-slate-500 dark:text-slate-400">Checking backend status...</span>
        )}
      </div>

      <div className="flex items-center justify-between px-4 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
        <span className="inline-flex items-center gap-1.5">
          <History className="h-3.5 w-3.5" />
          Recent Research
        </span>
        {history.length > 0 && <span>{history.length}</span>}
      </div>

      <div className="flex-1 overflow-y-auto px-2.5 pb-4">
        {history.length === 0 ? (
          <p className="px-2 py-4 text-xs text-slate-400 dark:text-slate-500">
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
                    onClick={() => {
                      onSelectTask(task);
                      if (onCloseMobile) onCloseMobile();
                    }}
                    className={`flex w-full items-start gap-2 rounded-xl py-2 pl-3 pr-8 text-left text-sm transition ${
                      isSelected
                        ? "bg-indigo-50 font-medium text-indigo-950 dark:bg-indigo-950/50 dark:text-indigo-100"
                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800/80 dark:hover:text-white"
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
                      className="absolute right-1.5 rounded-lg p-1 text-slate-400 opacity-0 transition hover:bg-rose-50 hover:text-rose-600 group-hover:opacity-100 dark:hover:bg-rose-950/60 dark:hover:text-rose-400"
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
