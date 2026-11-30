import { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  FolderKanban,
  Globe,
  History,
  Plus,
  Trash2,
  User,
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
  user,
  health,
  healthError,
  history,
  collections = [],
  selectedCollectionFilter = "ALL",
  onSelectCollectionFilter,
  onCreateCollection,
  onDeleteCollection,
  activeTaskId,
  onNewResearch,
  onSelectTask,
  onDeleteTask,
  onGoHome,
  onCloseMobile,
}) {
  const [showNewColForm, setShowNewColForm] = useState(false);
  const [newColName, setNewColName] = useState("");
  const [colBusy, setColBusy] = useState(false);

  const collectionMap = Object.fromEntries(collections.map((c) => [c.collection_id, c.name]));

  const filteredHistory = history.filter((t) => {
    if (selectedCollectionFilter === "ALL") return true;
    if (selectedCollectionFilter === "UNASSIGNED") return !t.collection_id;
    return t.collection_id === selectedCollectionFilter;
  });

  const handleCreateCol = async (e) => {
    e.preventDefault();
    if (!newColName.trim() || colBusy) return;
    setColBusy(true);
    try {
      const created = await onCreateCollection(newColName.trim());
      setNewColName("");
      setShowNewColForm(false);
      if (created && onSelectCollectionFilter) {
        onSelectCollectionFilter(created.collection_id);
      }
    } finally {
      setColBusy(false);
    }
  };

  return (
    <aside className="flex h-full w-72 shrink-0 flex-col border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800 md:hidden">
        <a
          href="#/"
          onClick={(e) => {
            if (onGoHome) {
              e.preventDefault();
              onGoHome();
            }
            if (onCloseMobile) onCloseMobile();
          }}
          className="flex items-center gap-2"
        >
          <img src="/logo.png" alt="WebTrace AI logo" className="h-7 w-7 rounded-lg object-contain" />
          <span className="text-sm font-bold text-slate-900 dark:text-white">WebTrace AI</span>
        </a>
        {onCloseMobile && (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close sidebar"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {user && (
        <div className="mx-3.5 mt-3.5 flex items-center gap-2 rounded-xl border border-indigo-100 bg-indigo-50/70 px-3 py-2 text-xs dark:border-indigo-900/50 dark:bg-indigo-950/30">
          <User className="h-4 w-4 shrink-0 text-indigo-600 dark:text-indigo-400" />
          <div className="min-w-0 flex-1">
            <p className="truncate font-semibold text-slate-900 dark:text-slate-100">
              {user.name}{" "}
              <span className="font-normal text-indigo-600 dark:text-indigo-400">
                @{user.username}
              </span>
            </p>
            <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">{user.email}</p>
          </div>
        </div>
      )}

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
              <span className="font-medium text-slate-700 dark:text-slate-300">AI Engine</span>
              <span
                className={`truncate font-medium ${
                  health.gemini_configured
                    ? "text-emerald-700 dark:text-emerald-400"
                    : "text-amber-700 dark:text-amber-400"
                }`}
              >
                {health.gemini_configured ? "Ready" : "Key Missing"}
              </span>
            </div>
          </div>
        ) : (
          <span className="text-slate-500 dark:text-slate-400">Checking backend status...</span>
        )}
      </div>

      {/* Research Collections */}
      <div className="mx-3.5 mb-3 rounded-xl border border-slate-200 bg-slate-50/60 p-2.5 dark:border-slate-800 dark:bg-slate-950/40">
        <div className="mb-2 flex items-center justify-between">
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            <FolderKanban className="h-3.5 w-3.5 text-indigo-500" />
            Collections
          </span>
          <button
            type="button"
            onClick={() => setShowNewColForm((prev) => !prev)}
            className="rounded px-1.5 py-0.5 text-[11px] font-medium text-indigo-600 hover:bg-indigo-50 dark:text-indigo-400 dark:hover:bg-indigo-950/50"
          >
            {showNewColForm ? "Cancel" : "+ New"}
          </button>
        </div>

        {showNewColForm && (
          <form onSubmit={handleCreateCol} className="mb-2 flex items-center gap-1.5">
            <input
              type="text"
              value={newColName}
              onChange={(e) => setNewColName(e.target.value)}
              placeholder="Project name..."
              minLength={2}
              maxLength={80}
              required
              className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            />
            <button
              type="submit"
              disabled={colBusy}
              className="rounded-lg bg-indigo-600 px-2 py-1 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Add
            </button>
          </form>
        )}

        <div className="flex flex-wrap gap-1">
          <button
            type="button"
            onClick={() => onSelectCollectionFilter?.("ALL")}
            className={`rounded-lg px-2 py-0.5 text-[11px] font-medium transition ${
              selectedCollectionFilter === "ALL"
                ? "bg-indigo-600 text-white"
                : "bg-white text-slate-600 hover:bg-slate-100 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            }`}
          >
            All ({history.length})
          </button>
          {collections.map((col) => (
            <div key={col.collection_id} className="group inline-flex items-center">
              <button
                type="button"
                onClick={() => onSelectCollectionFilter?.(col.collection_id)}
                className={`rounded-l-lg px-2 py-0.5 text-[11px] font-medium transition ${
                  selectedCollectionFilter === col.collection_id
                    ? "bg-indigo-600 text-white"
                    : "bg-white text-slate-600 hover:bg-slate-100 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
                }`}
              >
                {col.name}
              </button>
              <button
                type="button"
                onClick={() => onDeleteCollection?.(col.collection_id)}
                title="Delete collection"
                aria-label={`Delete collection ${col.name}`}
                className={`rounded-r-lg px-1 py-0.5 text-[10px] transition ${
                  selectedCollectionFilter === col.collection_id
                    ? "bg-indigo-700 text-indigo-100 hover:bg-rose-600"
                    : "bg-white text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:bg-slate-900 dark:hover:bg-rose-950/60"
                }`}
              >
                ×
              </button>
            </div>
          ))}
        </div>
      </div>

      <div className="flex items-center justify-between px-4 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
        <span className="inline-flex items-center gap-1.5">
          <History className="h-3.5 w-3.5" />
          Your History
        </span>
        {filteredHistory.length > 0 && <span>{filteredHistory.length}</span>}
      </div>

      <div className="flex-1 overflow-y-auto px-2.5 pb-4">
        {filteredHistory.length === 0 ? (
          <p className="px-2 py-4 text-xs text-slate-400 dark:text-slate-500">
            No research tasks in this view yet.
          </p>
        ) : (
          <ul className="space-y-1">
            {filteredHistory.map((task) => {
              const isSelected = task.task_id === activeTaskId;
              const colName = task.collection_id ? collectionMap[task.collection_id] : null;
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
                    <span className="min-w-0 flex-1">
                      <span className="line-clamp-2 block text-xs leading-relaxed">
                        {task.question}
                      </span>
                      {colName && (
                        <span className="mt-0.5 inline-block rounded bg-slate-200/70 px-1.5 py-0.5 text-[10px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                          {colName}
                        </span>
                      )}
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
