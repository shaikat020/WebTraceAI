import { useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Globe,
  Link2,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import BackendStatusCard from "./BackendStatusCard";

const STARTER_PROMPTS = [
  {
    title: "Cloud Platform Pricing",
    badge: "3 URLs",
    question:
      "Compare the free tier and pro/starter monthly prices of Vercel, Netlify, and Render, and tell me which one is cheapest.",
    urls: [
      "https://vercel.com/pricing",
      "https://www.netlify.com/pricing/",
      "https://render.com/pricing",
    ],
  },
  {
    title: "Hosting Price Search",
    badge: "Web Search",
    question:
      "Compare the annual subscription prices of three hosting providers and tell me which one is the cheapest.",
    urls: [],
  },
  {
    title: "Python Release Check",
    badge: "Follow Links",
    question:
      "What is the latest stable Python release listed on Python.org and what is Python's main purpose?",
    urls: ["https://www.python.org/"],
  },
];

export default function ResearchForm({
  health,
  healthError,
  checkingHealth,
  onRetryHealth,
  collections = [],
  defaultCollectionId = "",
  isSubmitting,
  isRunning,
  submitError,
  onSubmit,
}) {
  const [question, setQuestion] = useState("");
  const [urls, setUrls] = useState([""]);
  const [maxPages, setMaxPages] = useState(5);
  const [collectionId, setCollectionId] = useState(defaultCollectionId);

  const handleUrlChange = (index, value) => {
    setUrls((prev) => prev.map((item, i) => (i === index ? value : item)));
  };

  const addUrlField = () => {
    if (urls.length < 10) {
      setUrls((prev) => [...prev, ""]);
    }
  };

  const removeUrlField = (index) => {
    if (urls.length === 1) {
      setUrls([""]);
      return;
    }
    setUrls((prev) => prev.filter((_, i) => i !== index));
  };

  const applyStarter = (starter) => {
    setQuestion(starter.question);
    setUrls(starter.urls.length > 0 ? starter.urls : [""]);
  };

  const backendOffline = Boolean(healthError) && !health && !checkingHealth;

  const submitForm = () => {
    if (!question.trim() || isSubmitting || isRunning || backendOffline) return;
    const cleanedUrls = urls.map((u) => u.trim()).filter(Boolean);
    onSubmit({
      question: question.trim(),
      urls: cleanedUrls,
      maxPages,
      collectionId: collectionId || null,
    });
  };

  const handleFormSubmit = (e) => {
    e.preventDefault();
    submitForm();
  };

  const handleKeyDown = (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      submitForm();
    }
  };

  const hasCustomUrls = urls.some((u) => u.trim().length > 0);
  const geminiMissing = health && !health.gemini_configured;

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <BackendStatusCard
          variant="banner"
          health={health}
          healthError={healthError}
          checkingHealth={checkingHealth}
          onRetry={onRetryHealth}
          maintenanceMessage="Backend is currently under maintenance or restarting. You can browse saved work, while new research tasks are paused until connection resumes."
        />

        {geminiMissing && (
          <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-300">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
            <span>
              <strong>AI API key is not configured.</strong> Add your key to{" "}
              <code className="rounded bg-amber-100 px-1 py-0.5 dark:bg-amber-900/60">
                backend/.env
              </code>{" "}
              and restart the backend before starting a research task.
            </span>
          </div>
        )}

        <form onSubmit={handleFormSubmit} className="space-y-5">
          <div>
            <div className="mb-2 flex items-center justify-between">
              <label
                htmlFor="research-question"
                className="text-sm font-semibold text-slate-800 dark:text-slate-200"
              >
                Research Question
              </label>
              <span className="text-[11px] text-slate-400 dark:text-slate-500">
                Press Ctrl + Enter to run
              </span>
            </div>
            <textarea
              id="research-question"
              rows={3}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a natural-language question, e.g. Compare annual subscription prices of three hosting providers..."
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 placeholder-slate-400 transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder-slate-500 dark:focus:border-indigo-400"
              required
            />
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950/50">
            <div className="mb-2.5 flex items-center justify-between">
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                <Link2 className="h-3.5 w-3.5 text-indigo-500" />
                Target URLs{" "}
                <span className="font-normal normal-case text-slate-400 dark:text-slate-500">
                  (optional — leave blank for automatic search)
                </span>
              </label>
              <button
                type="button"
                onClick={addUrlField}
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-indigo-600 transition hover:bg-indigo-50 dark:text-indigo-400 dark:hover:bg-indigo-950/60"
              >
                <Plus className="h-3.5 w-3.5" /> Add URL
              </button>
            </div>

            <div className="space-y-2">
              {urls.map((url, idx) => (
                <div key={idx} className="flex items-center gap-2">
                  <input
                    type="url"
                    value={url}
                    onChange={(e) => handleUrlChange(idx, e.target.value)}
                    placeholder="https://example.com/pricing"
                    className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:placeholder-slate-500"
                  />
                  {(urls.length > 1 || url.trim()) && (
                    <button
                      type="button"
                      onClick={() => removeUrlField(idx)}
                      aria-label="Remove URL"
                      className="rounded-lg border border-slate-200 bg-white p-2 text-slate-400 transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600 dark:border-slate-700 dark:bg-slate-900 dark:hover:border-rose-900 dark:hover:bg-rose-950/60 dark:hover:text-rose-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>

          {submitError && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
              {submitError}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4 dark:border-slate-800">
            <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 font-medium ${
                  hasCustomUrls
                    ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
                    : "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                }`}
              >
                {hasCustomUrls ? (
                  <>
                    <Globe className="h-3.5 w-3.5" />
                    User-provided URLs
                  </>
                ) : (
                  <>
                    <Search className="h-3.5 w-3.5" />
                    Automatic web search
                  </>
                )}
              </span>

              <label className="inline-flex items-center gap-1.5">
                Max pages:
                <select
                  value={maxPages}
                  onChange={(e) => setMaxPages(Number(e.target.value))}
                  className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
                >
                  {[2, 3, 5, 8, 10].map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </label>

              {collections.length > 0 && (
                <label className="inline-flex items-center gap-1.5">
                  Collection:
                  <select
                    aria-label="Select research collection"
                    value={collectionId}
                    onChange={(e) => setCollectionId(e.target.value)}
                    className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
                  >
                    <option value="">None</option>
                    {collections.map((col) => (
                      <option key={col.collection_id} value={col.collection_id}>
                        {col.name}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            </div>

            <button
              type="submit"
              disabled={backendOffline || isSubmitting || isRunning || !question.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-indigo-500 dark:hover:bg-indigo-600"
            >
              <span>
                {backendOffline
                  ? "Backend Maintenance"
                  : isSubmitting
                  ? "Starting..."
                  : isRunning
                  ? "Researching..."
                  : "Start Research"}
              </span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </form>
      </section>

      <section>
        <div className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
          <Sparkles className="h-3.5 w-3.5" />
          Try an Example Investigation
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          {STARTER_PROMPTS.map((starter) => (
            <button
              key={starter.title}
              type="button"
              onClick={() => applyStarter(starter)}
              className="group flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-3.5 text-left transition hover:border-indigo-300 hover:shadow-sm dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-700"
            >
              <div>
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-900 group-hover:text-indigo-600 dark:text-slate-100 dark:group-hover:text-indigo-400">
                    {starter.title}
                  </span>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                    {starter.badge}
                  </span>
                </div>
                <p className="line-clamp-2 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                  {starter.question}
                </p>
              </div>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
