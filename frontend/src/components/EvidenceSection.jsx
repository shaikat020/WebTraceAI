import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  Globe,
  Quote,
  ScanSearch,
  X,
} from "lucide-react";
import PriceAnnotatedText from "./PriceAnnotatedText";

function getHostname(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

function HighlightedExcerpt({ excerpt, quote }) {
  const cleanQuote = (quote || "").replace(/\s+/g, " ").trim();
  if (!cleanQuote) {
    return <span>{excerpt}</span>;
  }

  const lowerExcerpt = excerpt.toLowerCase();
  const lowerQuote = cleanQuote.toLowerCase();
  const idx = lowerExcerpt.indexOf(lowerQuote);

  if (idx === -1) {
    return <span>{excerpt}</span>;
  }

  const before = excerpt.slice(0, idx);
  const matched = excerpt.slice(idx, idx + cleanQuote.length);
  const after = excerpt.slice(idx + cleanQuote.length);

  return (
    <>
      <span>{before}</span>
      <mark className="rounded bg-amber-200/90 px-1 py-0.5 font-medium text-slate-900 dark:bg-amber-400/30 dark:text-amber-100">
        {matched}
      </mark>
      <span>{after}</span>
    </>
  );
}

export default function EvidenceSection({ task, targetCurrency, rates }) {
  const [filter, setFilter] = useState("all");
  const [tracedItem, setTracedItem] = useState(null);

  useEffect(() => {
    if (!tracedItem) return undefined;
    const onKeyDown = (e) => {
      if (e.key === "Escape") setTracedItem(null);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [tracedItem]);

  const counts = useMemo(() => {
    const items = task?.evidence || [];
    const verified = items.filter((e) => e.verified).length;
    return {
      all: items.length,
      verified,
      unverified: items.length - verified,
    };
  }, [task?.evidence]);

  const evidenceList = task?.evidence || [];
  const sourcesList = task?.sources || [];

  if (!task || (evidenceList.length === 0 && sourcesList.length === 0)) {
    return null;
  }

  const filteredEvidence = evidenceList.filter((item) => {
    if (filter === "verified") return item.verified;
    if (filter === "unverified") return !item.verified;
    return true;
  });

  return (
    <div className="space-y-5">
      {evidenceList.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Supporting Evidence & Quotations
            </h2>

            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1 text-xs dark:border-slate-800 dark:bg-slate-950">
              {[
                { id: "all", label: `All (${counts.all})` },
                { id: "verified", label: `Verified (${counts.verified})` },
                { id: "unverified", label: `Unverified (${counts.unverified})` },
              ].map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setFilter(tab.id)}
                  className={`rounded-lg px-2.5 py-1 font-medium transition ${
                    filter === tab.id
                      ? "bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-white"
                      : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          {filteredEvidence.length === 0 ? (
            <p className="py-4 text-xs text-slate-500 dark:text-slate-400">
              No evidence items match this filter.
            </p>
          ) : (
            <div className="grid gap-3.5 md:grid-cols-2">
              {filteredEvidence.map((item, idx) => (
                <article
                  key={idx}
                  className={`flex flex-col justify-between rounded-xl border p-4 ${
                    item.verified
                      ? "border-emerald-200 bg-emerald-50/30 dark:border-emerald-900/50 dark:bg-emerald-950/20"
                      : "border-amber-200 bg-amber-50/40 dark:border-amber-900/50 dark:bg-amber-950/20"
                  }`}
                >
                  <div>
                    <div className="mb-2.5 flex items-start justify-between gap-2">
                      <p className="text-sm font-semibold leading-snug text-slate-900 dark:text-slate-100">
                        <PriceAnnotatedText
                          text={item.fact}
                          targetCurrency={targetCurrency}
                          rates={rates}
                        />
                      </p>
                      {item.verified ? (
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-300">
                          <CheckCircle2 className="h-3 w-3" /> Verified
                        </span>
                      ) : (
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-800 dark:bg-amber-900/60 dark:text-amber-300">
                          <AlertTriangle className="h-3 w-3" /> Unverified
                        </span>
                      )}
                    </div>

                    <blockquote className="mb-3 flex gap-2 rounded-lg border-l-2 border-indigo-400 bg-white/90 p-2.5 text-xs italic leading-relaxed text-slate-700 dark:border-indigo-500 dark:bg-slate-950/70 dark:text-slate-300">
                      <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400 dark:text-slate-500" />
                      <span>"{item.quote}"</span>
                    </blockquote>
                  </div>

                  <div className="flex flex-col gap-1.5 text-xs">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                        {getHostname(item.source_url)}
                      </span>
                      <a
                        href={item.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex min-w-0 flex-1 items-center gap-1 font-medium text-indigo-600 hover:text-indigo-800 hover:underline dark:text-indigo-400 dark:hover:text-indigo-300"
                      >
                        <span className="truncate">{item.page_title || item.source_url}</span>
                        <ExternalLink className="h-3 w-3 shrink-0" />
                      </a>
                    </div>

                    <div className="flex items-center justify-between gap-2">
                      {item.verification_note ? (
                        <span className="text-[11px] text-slate-500 dark:text-slate-400">
                          {item.verification_note}
                        </span>
                      ) : (
                        <span />
                      )}

                      {item.context_excerpt && (
                        <button
                          type="button"
                          onClick={() => setTracedItem(item)}
                          className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700 transition hover:bg-indigo-100 dark:border-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-300 dark:hover:bg-indigo-900/60"
                        >
                          <ScanSearch className="h-3 w-3" />
                          Trace in Page
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      )}

      {task.sources.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            <Globe className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            Inspected Sources ({task.sources.length})
          </h2>
          <ul className="divide-y divide-slate-100 text-sm dark:divide-slate-800">
            {task.sources.map((src, idx) => (
              <li key={idx} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <a
                  href={src.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                  <span>{src.title || src.url}</span>
                </a>
                <div className="flex items-center gap-2">
                  {src.error && (
                    <span className="text-xs text-rose-600 dark:text-rose-400">{src.error}</span>
                  )}
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium capitalize ${
                      src.status === "visited"
                        ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                        : "bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300"
                    }`}
                  >
                    {src.status}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      {tracedItem && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
          onClick={() => setTracedItem(null)}
        >
          <div
            className="w-full max-w-2xl rounded-2xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-800 dark:bg-slate-900"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-3 flex items-start justify-between gap-3 border-b border-slate-100 pb-3 dark:border-slate-800">
              <div>
                <div className="flex items-center gap-2">
                  <ScanSearch className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                    In-Page Quote Trace
                  </h3>
                </div>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  Highlighted verbatim inside the text extracted by Playwright from the live webpage.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setTracedItem(null)}
                aria-label="Close trace modal"
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mb-3 rounded-xl border border-emerald-200 bg-emerald-50/40 p-3 text-xs dark:border-emerald-900/50 dark:bg-emerald-950/20">
              <span className="font-semibold text-slate-900 dark:text-slate-100">Fact: </span>
              <span className="text-slate-700 dark:text-slate-300">{tracedItem.fact}</span>
            </div>

            <div className="max-h-72 overflow-y-auto rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed text-slate-700 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
              <HighlightedExcerpt excerpt={tracedItem.context_excerpt} quote={tracedItem.quote} />
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs">
              <a
                href={tracedItem.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 font-medium text-indigo-600 hover:underline dark:text-indigo-400"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                <span>{tracedItem.page_title || tracedItem.source_url}</span>
              </a>
              <button
                type="button"
                onClick={() => setTracedItem(null)}
                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 dark:bg-slate-800 dark:hover:bg-slate-700"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
