import { Globe, Loader2, RefreshCw, Wrench } from "lucide-react";

export default function BackendStatusCard({
  health,
  healthError,
  checkingHealth = false,
  onRetry,
  variant = "sidebar",
  maintenanceMessage = "Backend is currently under maintenance or restarting. Operations are paused until connection resumes.",
}) {
  const isConnected = Boolean(health);
  const isAiReady = Boolean(health?.gemini_configured);
  const isDown = Boolean(healthError) && !isConnected && !checkingHealth;

  if (variant === "banner") {
    if (!isDown) return null;
    return (
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-300">
        <span className="inline-flex min-w-0 flex-1 items-start gap-2">
          <Wrench className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
          <span>{maintenanceMessage}</span>
        </span>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-amber-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-amber-800 transition hover:bg-amber-100 dark:border-amber-800 dark:bg-slate-900 dark:text-amber-300 dark:hover:bg-amber-900/40"
          >
            <RefreshCw className="h-3 w-3" />
            Retry
          </button>
        )}
      </div>
    );
  }

  if (variant === "home") {
    return (
      <div className="mx-auto mt-7 inline-flex max-w-full flex-wrap items-center justify-center gap-x-4 gap-y-2 rounded-2xl border border-slate-200 bg-white/90 px-4 py-2.5 text-xs shadow-sm dark:border-slate-800 dark:bg-slate-900/90">
        <div className="flex items-center gap-1.5">
          <span className="font-medium text-slate-500 dark:text-slate-400">Backend</span>
          {checkingHealth && !isConnected ? (
            <span className="inline-flex items-center gap-1 font-semibold text-indigo-600 dark:text-indigo-400">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Connecting...
            </span>
          ) : isConnected ? (
            <span className="inline-flex items-center gap-1 font-semibold text-emerald-700 dark:text-emerald-400">
              <Globe className="h-3.5 w-3.5" />
              Connected
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 font-semibold text-amber-700 dark:text-amber-400">
              <Wrench className="h-3.5 w-3.5" />
              Under Maintenance
            </span>
          )}
        </div>

        <span className="hidden h-3.5 w-px bg-slate-200 dark:bg-slate-700 sm:inline-block" />

        <div className="flex items-center gap-1.5">
          <span className="font-medium text-slate-500 dark:text-slate-400">AI Engine</span>
          {checkingHealth && !isConnected ? (
            <span className="font-semibold text-slate-500 dark:text-slate-400">Standby</span>
          ) : isConnected ? (
            <span
              className={`font-semibold ${
                isAiReady
                  ? "text-emerald-700 dark:text-emerald-400"
                  : "text-amber-700 dark:text-amber-400"
              }`}
            >
              {isAiReady ? "Ready" : "Maintenance (Key Missing)"}
            </span>
          ) : (
            <span className="font-semibold text-amber-700 dark:text-amber-400">Unavailable</span>
          )}
        </div>

        {isDown && onRetry && (
          <>
            <span className="hidden h-3.5 w-px bg-slate-200 dark:bg-slate-700 sm:inline-block" />
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800 transition hover:bg-amber-100 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-300 dark:hover:bg-amber-900/50"
            >
              <RefreshCw className="h-3 w-3" />
              Retry
            </button>
          </>
        )}
      </div>
    );
  }

  return (
    <div className="mx-3.5 mb-3 rounded-xl border border-slate-200 bg-slate-50/80 p-3 text-xs dark:border-slate-800 dark:bg-slate-950/60">
      {checkingHealth && !isConnected ? (
        <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400">
          <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-500" />
          <span>Connecting to backend...</span>
        </div>
      ) : isConnected ? (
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
                isAiReady
                  ? "text-emerald-700 dark:text-emerald-400"
                  : "text-amber-700 dark:text-amber-400"
              }`}
            >
              {isAiReady ? "Ready" : "Maintenance"}
            </span>
          </div>
        </div>
      ) : (
        <div className="space-y-1.5 text-amber-700 dark:text-amber-400">
          <div className="flex items-center justify-between gap-2">
            <span className="font-medium text-slate-700 dark:text-slate-300">Backend</span>
            <span className="inline-flex items-center gap-1 font-medium">
              <Wrench className="h-3.5 w-3.5 shrink-0" /> Under Maintenance
            </span>
          </div>
          <div className="flex items-center justify-between gap-2">
            <span className="font-medium text-slate-700 dark:text-slate-300">AI Engine</span>
            <span className="font-medium">Unavailable</span>
          </div>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="mt-1 inline-flex items-center gap-1 text-[11px] font-semibold underline hover:opacity-80"
            >
              <RefreshCw className="h-3 w-3" />
              Retry connection
            </button>
          )}
        </div>
      )}
    </div>
  );
}
