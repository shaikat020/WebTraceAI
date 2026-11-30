export default function Footer({ compact = false }) {
  return (
    <footer
      className={`border-t border-slate-200 bg-white/90 text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-400 ${
        compact ? "mt-10 rounded-2xl border px-5 py-3.5" : "px-4 py-5 sm:px-6"
      }`}
    >
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <img
            src="/logo.png"
            alt="WebTrace AI logo"
            className="h-5 w-5 rounded object-contain"
          />
          <span className="font-semibold text-slate-800 dark:text-slate-200">WebTrace AI</span>
          <span className="hidden text-slate-400 sm:inline">•</span>
          <span className="hidden sm:inline">Evidence-Verified Web Information Retrieval</span>
        </div>

        <div className="flex items-center gap-2.5">
          <span>Built by Team</span>
          <span className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-950 px-2.5 py-1 shadow-sm dark:border-slate-700">
            <img
              src="/tasync.png"
              alt="Team TASync"
              className="h-5 w-auto rounded-sm object-contain"
            />
            <span className="font-semibold tracking-wide text-sky-300">TASync</span>
          </span>
          <span className="text-slate-400 dark:text-slate-500">© {new Date().getFullYear()}</span>
        </div>
      </div>
    </footer>
  );
}
